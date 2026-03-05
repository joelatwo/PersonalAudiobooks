from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from personal_audiobooks.cli import app
from personal_audiobooks.models import ExtractionResult

runner = CliRunner()


def test_extract_pdf_command_outputs_summary(monkeypatch) -> None:
    def fake_extract(_options):
        return ExtractionResult(
            book_name="sample_book",
            text_dir=Path("outputs/sample_book/text"),
            validation_dir=Path("outputs/sample_book/validation"),
            chapters_written=3,
            chapters_skipped=1,
            manifest_path=Path("outputs/sample_book/validation/chapter_manifest.json"),
        )

    monkeypatch.setattr("personal_audiobooks.cli.extract_pdf_chapters", fake_extract)

    result = runner.invoke(
        app,
        [
            "extract-pdf",
            "--input",
            "inputs/books/book.pdf",
            "--output",
            "outputs",
            "--fallback-pages",
            "20",
        ],
    )

    assert result.exit_code == 0
    assert "Book: sample_book" in result.stdout
    assert "Chapters written: 3" in result.stdout
    assert "Chapters skipped: 1" in result.stdout
