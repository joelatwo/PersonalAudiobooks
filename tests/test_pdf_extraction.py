from __future__ import annotations

import json
from pathlib import Path

import fitz
import pytest

from personal_audiobooks.pdf_extraction import (
    ExtractPdfOptions,
    _clean_text,
    extract_pdf_chapters,
)


def _create_pdf(path: Path, pages: list[str]) -> None:
    doc = fitz.open()
    for text in pages:
        page = doc.new_page()
        page.insert_text((72, 72), text)
    doc.save(path)
    doc.close()


def test_extract_pdf_chapters_writes_outputs_and_manifest(tmp_path: Path) -> None:
    input_pdf = tmp_path / "Sample Book.pdf"
    output_root = tmp_path / "outputs"

    _create_pdf(
        input_pdf,
        [
            "Chapter 1\nThis is chapter one.",
            "More chapter one text.",
            "Chapter 2\nThis is chapter two.",
            "More chapter two text.",
        ],
    )

    result = extract_pdf_chapters(ExtractPdfOptions(input_pdf=input_pdf, output_root=output_root))

    assert result.book_name == "sample_book"
    assert result.chapters_written == 2
    assert result.chapters_skipped == 0

    chapter_1 = result.text_dir / "chapter_01.txt"
    chapter_2 = result.text_dir / "chapter_02.txt"
    assert chapter_1.exists()
    assert chapter_2.exists()
    assert "Chapter 1" in chapter_1.read_text(encoding="utf-8")
    assert "More chapter one text." in chapter_1.read_text(encoding="utf-8")
    assert "Chapter 2" in chapter_2.read_text(encoding="utf-8")

    manifest = json.loads(result.manifest_path.read_text(encoding="utf-8"))
    assert len(manifest["chapters"]) == 2
    assert manifest["chapters"][0]["title"].lower().startswith("chapter 1")
    assert manifest["chapters"][1]["source_page_start"] == 3


def test_extract_pdf_chapters_uses_fallback_when_no_headings(tmp_path: Path) -> None:
    input_pdf = tmp_path / "book.pdf"
    output_root = tmp_path / "outputs"

    _create_pdf(
        input_pdf,
        [
            "No heading page 1",
            "No heading page 2",
            "No heading page 3",
            "No heading page 4",
            "No heading page 5",
        ],
    )

    result = extract_pdf_chapters(
        ExtractPdfOptions(
            input_pdf=input_pdf,
            output_root=output_root,
            fallback_pages_per_chapter=2,
        )
    )

    manifest = json.loads(result.manifest_path.read_text(encoding="utf-8"))
    assert len(manifest["chapters"]) == 3
    assert manifest["chapters"][0]["title"] == "Section 1"
    assert manifest["chapters"][2]["source_page_end"] == 5


def test_extract_pdf_chapters_resumable_skip_and_force(tmp_path: Path) -> None:
    input_pdf = tmp_path / "book.pdf"
    output_root = tmp_path / "outputs"

    _create_pdf(input_pdf, ["Chapter 1\nA", "Chapter 2\nB"])

    first = extract_pdf_chapters(ExtractPdfOptions(input_pdf=input_pdf, output_root=output_root))
    assert first.chapters_written == 2
    assert first.chapters_skipped == 0

    second = extract_pdf_chapters(ExtractPdfOptions(input_pdf=input_pdf, output_root=output_root))
    assert second.chapters_written == 0
    assert second.chapters_skipped == 2

    third = extract_pdf_chapters(
        ExtractPdfOptions(input_pdf=input_pdf, output_root=output_root, force=True)
    )
    assert third.chapters_written == 2
    assert third.chapters_skipped == 0


def test_extract_pdf_chapters_missing_input_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        extract_pdf_chapters(
            ExtractPdfOptions(input_pdf=tmp_path / "missing.pdf", output_root=tmp_path / "out")
        )


def test_clean_text_removes_numbers_and_repairs_hyphenation() -> None:
    text = "1\nword-\nwrap\n\n\nparagraph\nII\n"
    cleaned = _clean_text(text)
    assert "1" not in cleaned
    assert "wordwrap" in cleaned
    assert "paragraph" in cleaned
