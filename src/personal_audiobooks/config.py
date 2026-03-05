from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ProjectPaths:
    base_dir: Path = Path(".")

    @property
    def inputs(self) -> Path:
        return self.base_dir / "inputs"

    @property
    def books(self) -> Path:
        return self.inputs / "books"

    @property
    def outputs(self) -> Path:
        return self.base_dir / "outputs"

    def book_output(self, book_name: str) -> Path:
        return self.outputs / book_name
