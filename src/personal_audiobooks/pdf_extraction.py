from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

import fitz

from personal_audiobooks.models import Chapter, ExtractionResult
from personal_audiobooks.utils import atomic_write_text, sanitize_name

CHAPTER_HEADING_RE = re.compile(
    r"^(prologue|epilogue|chapter\s+[\divxlcdm]+|chapter\s+\d+|part\s+[\divxlcdm]+|part\s+\d+)\b.*$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ExtractPdfOptions:
    input_pdf: Path
    output_root: Path
    force: bool = False
    fallback_pages_per_chapter: int = 25


def extract_pdf_chapters(options: ExtractPdfOptions) -> ExtractionResult:
    if not options.input_pdf.exists():
        raise FileNotFoundError(f"Input PDF not found: {options.input_pdf}")

    book_name = sanitize_name(options.input_pdf.stem)
    book_root = options.output_root / book_name
    text_dir = book_root / "text"
    validation_dir = book_root / "validation"
    text_dir.mkdir(parents=True, exist_ok=True)
    validation_dir.mkdir(parents=True, exist_ok=True)

    pages = _read_pdf_pages(options.input_pdf)
    chapters = _split_into_chapters(pages, options.fallback_pages_per_chapter)

    written, skipped = _write_chapters(chapters, text_dir, options.force)
    manifest_path = _write_manifest(chapters, validation_dir)

    return ExtractionResult(
        book_name=book_name,
        text_dir=text_dir,
        validation_dir=validation_dir,
        chapters_written=written,
        chapters_skipped=skipped,
        manifest_path=manifest_path,
    )


def _read_pdf_pages(pdf_path: Path) -> list[tuple[int, str]]:
    pages: list[tuple[int, str]] = []
    with fitz.open(pdf_path) as doc:
        for idx, page in enumerate(doc):
            raw = page.get_text("text") or ""
            cleaned = _clean_text(raw)
            pages.append((idx + 1, cleaned))
    return pages


def _clean_text(text: str) -> str:
    lines = [line.strip() for line in text.splitlines()]
    lines = [line for line in lines if line]

    filtered: list[str] = []
    for line in lines:
        if re.fullmatch(r"\d+", line):
            continue
        if len(line) <= 3 and line.lower() in {"ii", "iii", "iv", "v"}:
            continue
        filtered.append(line)

    merged = "\n".join(filtered)
    merged = re.sub(r"(\w)-\n(\w)", r"\1\2", merged)
    merged = re.sub(r"\n{3,}", "\n\n", merged)
    return merged.strip()


def _split_into_chapters(
    pages: list[tuple[int, str]],
    fallback_pages_per_chapter: int,
) -> list[Chapter]:
    heading_starts: list[tuple[int, str, int]] = []

    for page_num, text in pages:
        for line in text.splitlines()[:10]:
            if CHAPTER_HEADING_RE.match(line.strip()):
                heading_starts.append((page_num, line.strip(), page_num))
                break

    if not heading_starts:
        return _fallback_split(pages, fallback_pages_per_chapter)

    chapters: list[Chapter] = []
    for index, (start_page, title, _) in enumerate(heading_starts, start=1):
        end_page = pages[-1][0]
        if index < len(heading_starts):
            end_page = heading_starts[index][0] - 1

        selected_text = [text for page_num, text in pages if start_page <= page_num <= end_page]
        chapter_text = "\n\n".join([part for part in selected_text if part]).strip()
        if not chapter_text:
            continue

        chapters.append(
            Chapter(
                number=len(chapters) + 1,
                title=title,
                text=chapter_text,
                source_page_start=start_page,
                source_page_end=end_page,
            )
        )

    return chapters if chapters else _fallback_split(pages, fallback_pages_per_chapter)


def _fallback_split(pages: list[tuple[int, str]], pages_per_chunk: int) -> list[Chapter]:
    if pages_per_chunk <= 0:
        pages_per_chunk = 25

    chapters: list[Chapter] = []
    chunk: list[tuple[int, str]] = []

    for page_num, text in pages:
        chunk.append((page_num, text))
        if len(chunk) >= pages_per_chunk:
            chapters.append(_chapter_from_chunk(chapters, chunk))
            chunk = []

    if chunk:
        chapters.append(_chapter_from_chunk(chapters, chunk))

    return chapters


def _chapter_from_chunk(existing: list[Chapter], chunk: list[tuple[int, str]]) -> Chapter:
    number = len(existing) + 1
    start_page = chunk[0][0]
    end_page = chunk[-1][0]
    text = "\n\n".join([value for _, value in chunk if value]).strip()
    return Chapter(
        number=number,
        title=f"Section {number}",
        text=text,
        source_page_start=start_page,
        source_page_end=end_page,
    )


def _write_chapters(chapters: list[Chapter], text_dir: Path, force: bool) -> tuple[int, int]:
    written = 0
    skipped = 0

    for chapter in chapters:
        out_path = text_dir / chapter.file_name
        if out_path.exists() and out_path.stat().st_size > 0 and not force:
            skipped += 1
            continue
        atomic_write_text(out_path, chapter.text + "\n")
        written += 1

    return written, skipped


def _write_manifest(chapters: list[Chapter], validation_dir: Path) -> Path:
    manifest_path = validation_dir / "chapter_manifest.json"
    manifest = {
        "chapters": [
            {
                "file": chapter.file_name,
                "title": chapter.title,
                "number": chapter.number,
                "source_page_start": chapter.source_page_start,
                "source_page_end": chapter.source_page_end,
            }
            for chapter in chapters
        ]
    }
    atomic_write_text(manifest_path, json.dumps(manifest, indent=2) + "\n")
    return manifest_path
