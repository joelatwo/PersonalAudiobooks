# Project Design Document

## Project Overview
**Application Type:** Desktop application (offline-capable)

**Purpose:** Convert PDF books into audiobooks using custom trained voices

**Current Scope (v1):** Single custom voice for entire book narration

**Future Scope:** Multiple voices - one per character + dedicated narrator voice

**Key Constraint:** Must run completely offline once built (no internet dependency)

**Usage Context:** Personal use only, no distribution of audiobooks or application

## Core Functionality
### Voice Training Capability
- Train custom voices from audio/video samples provided by user
- **Primary source:** YouTube clips of actors/speakers
- Support both audio and video input formats for training data
- Store trained voice models for reuse
- **Acceptable training time:** Overnight to 1 day per voice
- **Training frequency:** Infrequent (voices trained once and reused)

### Phase 1 (MVP)
- Accept PDF book input
- Extract text from PDF
- Convert text to speech using single trained custom voice
- Output audio file(s) in common format(s)

### Phase 2 (Future)
- Character identification and dialogue attribution
- Multiple voice assignment (per character + narrator)
- Voice switching based on speaker

## Architecture: Pipeline Design
**Philosophy:** Modular pipeline with file-based transformations
- Each step takes input file(s) and produces output file(s)
- Steps are independently repeatable if they fail
- Intermediate outputs are persisted for debugging/recovery

### Proposed Pipeline Stages
1. **Voice Training Pipeline** (manual video/audio preparation)
   - Input: Local audio/video files (manually downloaded by user)
   - Output: Trained voice model file(s)
   - Duration: Overnight to 24 hours acceptable
   - Hardware: GPU preferred, CPU fallback
   - Note: User handles downloading from YouTube or other sources
   
   **Training Data Requirements:**
   - Target duration: 10-60 minutes of clean speech per voice
   - Multiple audio samples acceptable (system will concatenate automatically)
   - User provides raw files, no manual stitching required
   - Quality over quantity - prefer clean isolated speech
   
   **Sub-stages:**
   
   a. **Audio Extraction & Preprocessing**
      - Input: Video/audio files (multiple files per voice)
      - Output: Cleaned audio files ready for training
      - Process:
        - Extract audio from video files (if applicable)
        - Concatenate multiple samples automatically
        - Normalize volume levels
        - Noise reduction/cleanup
        - Silence trimming (remove long pauses)
        - **Voice isolation/separation (OPTIONAL - best effort)**
          - Optional feature to attempt isolating target voice
          - May use voice separation model (e.g., Demucs, Spleeter)
          - Warning: Quality degradation expected, artifacts likely
          - **Recommended approach:** Manually select clips where target voice is isolated
            - Prefer: interviews, monologues, narration, solo scenes
            - Avoid: dialogue-heavy scenes with multiple overlapping speakers
   
   b. **Audio Quality Analysis**
      - Input: Preprocessed audio files
      - Output: Quality report
      - Process:
        - Check sample rate, bitrate
        - Detect excessive noise/distortion
        - Measure total clean speech duration
        - Warn if insufficient data (<10 minutes) or poor quality
        - Provide recommendations for improvement
        - Report actual usable duration after preprocessing
   
   c. **Voice Model Training**
      - Input: Validated, preprocessed audio (concatenated from all samples)
      - Output: Trained voice model file
      - Process: Run TTS training algorithm
      - Duration: Overnight acceptable

2. **PDF Processing Pipeline**
   - Input: PDF book
   - Output: Extracted text file(s) - **one per chapter**
   - Process: Parse PDF, identify chapter boundaries, split text
   - **Chapter Detection Strategy:**
     - Primary: Automatic detection using heuristics (headings, formatting, page breaks)
       - Look for patterns: "Chapter X", "CHAPTER X", numbered sections
       - Detect font size changes (chapter headings often larger)
       - Analyze page breaks and formatting changes
     - Fallback: Fixed page-based splitting if no clear chapters detected
       - Default split size: TBD (e.g., every 20-30 pages)
       - User-configurable threshold
   - **Text Cleanup:**
     - Use library for PDF text extraction cleanup
     - Remove headers/footers, page numbers
     - Fix hyphenation, spacing issues
     - Handle multi-column layouts

3. **Text Validation/Error Detection Pipeline** (NEW)
   - Input: Extracted text file(s) from PDF processing
   - Output: Error report + optionally cleaned text + **chapter manifest**
   - Process: Scan for common issues
     - Detect OCR errors (garbled characters, nonsense words)
     - Identify formatting artifacts (excessive newlines, broken sentences)
     - Flag suspicious patterns (missing punctuation, mixed character sets)
     - Generate human-readable report for manual review
   - **Chapter Manifest Generation:**
     - Create index file mapping chapter files to actual titles
     - Handle edge cases: Prologue, Epilogue, Parts, unnumbered sections
     - Format: JSON or simple text file for easy reference
     - Example: `chapter_01.txt -> "Prologue"`, `chapter_02.txt -> "Chapter 1: The Beginning"`
   - Goal: Catch quality issues before expensive TTS generation

4. **Text-to-Speech Pipeline**
   - Input: Validated chapter text file(s) + Voice model(s)
   - Output: Audio file(s) - **one per chapter**
   - Process: Generate speech for each chapter independently
   - **TTS Configuration:**
     - Default settings for MVP (speed, pauses, etc.)
     - Configurable via config file or CLI flags for future tuning
     - Parameters to expose:
       - Speaking speed/pace
       - Sentence/paragraph pause duration
       - Pronunciation dictionary (for character names, fantasy terms)
       - Audio quality settings (sample rate, bitrate)
     - Note: Start with defaults, iterate based on actual output quality

5. **Audio Assembly Pipeline**
   - Input: Multiple chapter audio files + chapter manifest (from validation step)
   - Output: Single audiobook file (combined chapters)
   - Process: 
     - Concatenate chapter audio files in order
     - Embed chapter markers using chapter manifest data
       - Use actual chapter titles from manifest (e.g., "Prologue", "Chapter 1: The Beginning")
       - Calculate timestamps for each chapter boundary
     - Add audiobook metadata
       - Book title (from filename or user input)
       - Author (optional, user-provided)
       - Narrator/voice model name
       - Total duration
     - Output format: M4B (audiobook format with chapter support) or similar
   - **Separate CLI command** - runs independently after all chapter audio generated
   - Benefits of separation:
     - Can re-assemble without regenerating audio
     - Can update metadata/chapter markers without re-running TTS
     - Faster iteration on final output formatting

## Technical Requirements
### Platform
- **Target OS:** Linux (primary recommendation for ML/TTS tooling)
- **Fallback:** Windows with WSL2 or native Python environment
- Offline operation required (all dependencies must be bundled or locally installable)

### Programming Language
- **Primary Language:** Python
- **Rationale:** Voice cloning ecosystem is Python-based (PyTorch/TensorFlow)
- **CLI Framework:** TBD (click, typer, argparse, or similar)
- **Version:** Python 3.10+ recommended for ML library compatibility

### Hardware Assumptions
- **RAM:** 16GB available
- **GPU:** Unknown/Variable
  - If NVIDIA GPU available: Use CUDA acceleration for training/inference
  - If no compatible GPU: CPU-only mode acceptable
  - Training time expectation: Longer durations acceptable (multi-day training OK)
- **Storage:** 
  - Voice models: ~500MB-2GB per model
  - Intermediate audio: ~100-500MB per book (depends on length)
  - Final audiobook: ~50-200MB per book (compressed M4B)
  - Recommend: 20GB+ free space for comfortable operation
- **CPU:** Modern multi-core processor assumed (specific model TBD)

**Performance Trade-offs:**
- GPU training: Hours to overnight
- CPU training: Days (acceptable per user requirements)
- TTS generation: Slower on CPU but still reasonable for chapter-by-chapter processing
- User priority: Correctness and quality over speed

### Audio Output Specifications
- **Granularity:** One audio file per chapter
- **Chapter format:** MP3 or WAV (configurable)
- **Final assembly format:** M4B (MPEG-4 audiobook format)
  - Native chapter marker support
  - Compatible with most phone audiobook apps (Apple Books, etc.)
  - Better compression than WAV, metadata support superior to MP3
- **Quality settings:** TBD (bitrate, sample rate)

## User Interface/Experience
### Primary Interface
- **Command-line interface (CLI)** for pipeline execution
- Each pipeline stage invoked via separate CLI commands
- File paths as inputs/outputs for modularity

### CLI Command Structure
**Option 1: Single orchestrator script with subcommands**
```bash
audiobook-builder train-voice --input inputs/audio_samples/morgan_freeman/ --name morgan_freeman
audiobook-builder extract-pdf --input inputs/books/hp_book1.pdf --output outputs/hp_book1/
audiobook-builder validate-text --input outputs/hp_book1/text/
audiobook-builder generate-audio --text outputs/hp_book1/text/ --voice morgan_freeman --output outputs/hp_book1/audio/
audiobook-builder assemble --input outputs/hp_book1/audio/ --output outputs/hp_book1/final/
```

**Option 2: Separate module scripts**
```bash
python train_voice.py --input inputs/audio_samples/morgan_freeman/ --name morgan_freeman
python extract_pdf.py --input inputs/books/hp_book1.pdf --output outputs/hp_book1/
python validate_text.py --input outputs/hp_book1/text/
python generate_audio.py --text outputs/hp_book1/text/ --voice morgan_freeman --output outputs/hp_book1/audio/
python assemble_audio.py --input outputs/hp_book1/audio/ --output outputs/hp_book1/final/
```

**Recommendation:** Option 1 (single script with subcommands) using Click or Typer
- Cleaner interface
- Easier to maintain consistent argument patterns
- Built-in help system
- Can add `--dry-run`, `--verbose`, `--force` flags globally

### Test Execution
**Testing Framework:** pytest (Python standard)

**Test Organization:**
```
tests/
├── test_voice_training.py
├── test_pdf_extraction.py
├── test_text_validation.py
├── test_tts_generation.py
├── test_audio_assembly.py
├── conftest.py              # Shared fixtures, test data setup
└── fixtures/                # Sample files for testing
    ├── sample_audio.wav
    ├── sample_book.pdf
    └── expected_outputs/
```

**Running Tests:**
```bash
# Run all tests
pytest

# Run specific module tests
pytest tests/test_pdf_extraction.py

# Run with coverage
pytest --cov=src tests/

# Verbose output
pytest -v
```

**Test-Driven Development Flow:**
1. Write tests for a module first (defining expected behavior)
2. Implement the module to pass tests
3. Run tests continuously during development
4. Only move to next module when tests pass

**Integration with CI:**
- Each module has unit tests
- Integration tests verify module connections
- Can run automatically on code changes (if using git)

### Optional Enhancements (if beneficial)
- Progress indicators for long-running operations (training, TTS generation)
- Simple web UI for monitoring training progress
- Log files for debugging failed steps

### UX Goals
- Simple, scriptable commands
- Clear error messages when steps fail
- Ability to resume from any pipeline stage
- Transparent file system organization (easy to find intermediate outputs)
- Tests validate each stage before proceeding

## Data & State Management
### Directory Structure
**Approach:** Input/Output folder separation with book-specific organization

```
project_root/
├── inputs/
│   ├── audio_samples/          # Voice training audio/video files
│   │   └── [voice_name]/       # e.g., "morgan_freeman/"
│   │       ├── sample1.mp4
│   │       ├── sample2.wav
│   │       └── ...
│   └── books/                  # PDF files to convert
│       └── [book_name].pdf     # e.g., "harry_potter_book1.pdf"
│
├── outputs/
│   ├── models/                 # Trained voice models
│   │   ├── [voice_name]/       # Per-voice folder
│   │   │   ├── preprocessed_audio/  # Cleaned audio files
│   │   │   │   ├── sample1_clean.wav
│   │   │   │   └── ...
│   │   │   ├── quality_report.txt   # Audio quality analysis
│   │   │   └── [voice_name].pth     # Final trained model
│   │   └── ...
│   │
│   ├── [book_name]/            # Per-book output folder
│   │   ├── text/               # Extracted text
│   │   │   ├── chapter_01.txt
│   │   │   ├── chapter_02.txt
│   │   │   └── ...
│   │   │
│   │   ├── validation/         # Error detection reports
│   │   │   ├── validation_report.txt
│   │   │   └── chapter_manifest.json  # Maps files to actual chapter titles
│   │   │
│   │   ├── audio/              # Generated chapter audio
│   │   │   ├── chapter_01.mp3
│   │   │   ├── chapter_02.mp3
│   │   │   └── ...
│   │   │
│   │   └── final/              # Assembled audiobook
│   │       └── [book_name]_complete.m4b
│   │
│   └── logs/                   # Pipeline execution logs
│       └── [timestamp]_[pipeline_stage].log
```

### File Naming Conventions
- Book names: Sanitized filename from PDF (remove special chars, spaces to underscores)
- Chapters: Zero-padded numbers (chapter_01, chapter_02, etc.) or page ranges if no chapters
- Voice models: Descriptive name provided by user during training

### Workflow Constraints
- **Single book processing:** System designed for processing one book at a time
- **No concurrent operations:** Sequential pipeline execution
- **State persistence:** All intermediate files preserved for debugging/re-running steps

## Integration & Dependencies
### Error Handling & Resumability
**Philosophy:** Smart resume - skip completed work automatically

**Behavior:**
- Each pipeline stage checks for existing output files before processing
- If output file exists and is valid, skip that item
- Only process missing or incomplete outputs
- User can force full regeneration with `--force` or `--overwrite` flag

**Atomic File Writing (prevent corruption):**
- Write to temporary file first (e.g., `chapter_15.mp3.tmp`)
- Only rename to final name after successful completion
- If process crashes, temp files are ignored on resume
- Failed temp files are automatically cleaned up or left for manual inspection
- Prevents partial/corrupted files from being counted as "complete"

**Examples:**
- TTS generation finds chapters 1-14 already exist → starts from chapter 15
- Audio assembly finds final audiobook exists → skips (unless forced)
- PDF extraction finds text files → skips extraction (unless forced)

**Validation:**
- File existence and non-zero size checks
- Temp file pattern recognition (*.tmp, *.partial, etc.)
- Optional: Basic format validation (audio files have valid headers)
- Log which items were skipped vs. processed

**Manual Override:**
- User can delete specific output files to force regeneration
- Clear error messages indicate which file failed
- Logs include full file paths for easy manual cleanup

**Benefits:**
- Long-running pipelines can be interrupted and resumed
- Failed steps only re-run failed portions
- No wasted compute regenerating successful outputs
- Clear visibility into what's complete vs. pending
- Corrupted files won't block progress or cause confusion

### Dependency Management
**See:** `library_research.md` for detailed library options and comparisons

**High-level approach:**
- Use virtual environment (venv) for isolation
- Pin dependencies in requirements.txt for reproducibility
- Separate requirements files:
  - `requirements.txt` - Core dependencies
  - `requirements-dev.txt` - Testing and development tools
  - `requirements-gpu.txt` - GPU-specific packages (PyTorch CUDA, etc.)

**Installation Strategy:**
- Auto-detect GPU availability
- Install appropriate PyTorch version (CPU vs CUDA)
- Handle external dependencies (FFmpeg, MP4Box) with clear instructions

**Key Dependencies (finalized):**
- **TTS Engine:** XTTS v2 (Coqui) - voice cloning with minimal samples
- **PDF Extraction:** PyMuPDF (fitz)
- **Audio Processing:** pydub, FFmpeg
- **CLI Framework:** Typer
- **Testing:** pytest
- **Progress:** tqdm

**Offline Considerations:**
- All Python packages can be pre-downloaded and cached
- External tools (FFmpeg) need manual installation
- ML models need one-time download, then cached locally
- Document all downloads needed for full offline operation

## Success Criteria
### MVP Milestone (Phase 1)
**Goal:** Successfully convert one small book using one trained voice

**Definition of Success:**
1. Train a single voice model from user-provided audio samples
2. Extract and validate text from a short PDF book (e.g., 50-100 pages)
3. Generate chapter-by-chapter audio with trained voice
4. Assemble final M4B audiobook with chapter markers
5. Audio quality is intelligible and reasonably natural-sounding
6. Process completes end-to-end without manual intervention (after initial setup)

**Test Book Characteristics:**
- Short length: 50-100 pages
- Clear chapter structure (for testing chapter detection)
- Standard formatting (not heavily stylized PDF)

### Testing Strategy
**Purpose:** Validate each pipeline stage independently to catch issues early

**Philosophy:** Test-Driven Development (TDD)
- Write tests before implementation
- Each module is independently testable
- Tests define the contract/interface for each module
- Continuous validation during development

**Test Suite Components:**

1. **Voice Training Tests** (`test_voice_training.py`)
   - Input validation: Verify audio files are readable, correct format
   - Preprocessing verification: Check normalized audio outputs
   - Quality checks: Ensure sufficient duration, acceptable noise levels
   - Model output: Confirm trained model file exists and is loadable
   - **Test fixtures:** Sample audio files (5-10 seconds of speech)

2. **PDF Processing Tests** (`test_pdf_extraction.py`)
   - Text extraction: Verify text is readable, not garbled
   - Chapter detection: Confirm chapters identified correctly (compare to expected)
   - File output: Check one text file per chapter exists
   - Manifest validation: Verify chapter titles mapped correctly
   - **Test fixtures:** Small sample PDF with known structure (2-3 chapters)

3. **Text Validation Tests** (`test_text_validation.py`)
   - Error detection: Confirm validation catches known bad patterns
   - Character encoding: Verify UTF-8 compliance
   - Completeness: Check no chapters are empty or truncated
   - **Test fixtures:** Text files with intentional errors for detection

4. **TTS Generation Tests** (`test_tts_generation.py`)
   - Audio generation: Verify audio files created for each chapter
   - Format validation: Check audio files are playable, correct format
   - Duration sanity check: Audio length roughly matches text length
   - Quality spot-check: Listen to first/last 30 seconds of sample chapter
   - **Test fixtures:** Short text samples (1-2 paragraphs), pre-trained test model

5. **Audio Assembly Tests** (`test_audio_assembly.py`)
   - Concatenation: Verify all chapters included in final file
   - Chapter markers: Confirm markers present and at correct timestamps
   - Metadata: Check title, author, duration embedded correctly
   - Playback test: Open in audio player, verify seekable chapters
   - **Test fixtures:** 2-3 short audio files with known durations

**Testing Approach:**
- **Unit tests:** Test individual functions/components in isolation
- **Integration tests:** Test module connections (e.g., PDF extraction → text validation)
- **End-to-end test:** Small complete workflow (train voice → process tiny book → generate audio)
- Automated tests where possible (file existence, format validation, parsing)
- Manual spot-checks for quality (listen to samples, read extracted text)
- Test data: Small sample book with known characteristics
- CI/CD considerations: Tests should be runnable independently

**Test Execution Workflow:**
```bash
# Before implementing a module
pytest tests/test_module.py  # Should fail (TDD red phase)

# During implementation
pytest tests/test_module.py  # Iterate until passing (TDD green phase)

# Before moving to next module
pytest tests/test_module.py  # All tests pass (TDD refactor phase)
pytest                        # All existing tests still pass
```

**Benefits:**
- Catch issues early (don't waste hours on TTS if text extraction is broken)
- Verify each stage before proceeding to next
- Easier debugging (know exactly which stage failed)
- Confidence in end-to-end process
- Regression prevention (new changes don't break existing functionality)
- Living documentation (tests show how modules should be used)

### Future Success Criteria (Phase 2)
- Multiple voice support (character + narrator)
- Handle longer, more complex books
- Improved voice quality and naturalness
- Character dialogue detection and attribution

---
*Document created: 2026-02-23*
*Last updated: 2026-02-23*