from __future__ import annotations

from pathlib import Path

import typer

from personal_audiobooks.pdf_extraction import ExtractPdfOptions, extract_pdf_chapters

app = typer.Typer(help="Personal Audiobooks pipeline CLI")


@app.command("extract-pdf")
def extract_pdf(
    input_pdf: Path = typer.Option(..., "--input", help="Path to source PDF"),
    output_root: Path = typer.Option(Path("outputs"), "--output", help="Output root directory"),
    force: bool = typer.Option(False, "--force", help="Overwrite existing chapter files"),
    fallback_pages_per_chapter: int = typer.Option(
        25,
        "--fallback-pages",
        min=1,
        help="Pages per chunk when chapter headings are not detected",
    ),
) -> None:
    """Extract and split a PDF into chapter text files."""
    result = extract_pdf_chapters(
        ExtractPdfOptions(
            input_pdf=input_pdf,
            output_root=output_root,
            force=force,
            fallback_pages_per_chapter=fallback_pages_per_chapter,
        )
    )

    typer.echo(f"Book: {result.book_name}")
    typer.echo(f"Text output: {result.text_dir}")
    typer.echo(f"Manifest: {result.manifest_path}")
    typer.echo(f"Chapters written: {result.chapters_written}")
    typer.echo(f"Chapters skipped: {result.chapters_skipped}")


if __name__ == "__main__":
    app()
