from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Chapter:
    number: int
    title: str
    text: str
    source_page_start: int
    source_page_end: int

    @property
    def file_name(self) -> str:
        return f"chapter_{self.number:02d}.txt"


@dataclass(frozen=True)
class ExtractionResult:
    book_name: str
    text_dir: Path
    validation_dir: Path
    chapters_written: int
    chapters_skipped: int
    manifest_path: Path
