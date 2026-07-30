"""Core data types shared by the diff reader, the rules and the reporters."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Severity(str, Enum):
    ERROR = "error"
    WARN = "warn"

    def __str__(self) -> str:  # keeps f-strings readable
        return self.value


@dataclass(frozen=True)
class Finding:
    """One problem found on one line."""

    rule: str
    severity: Severity
    path: str
    line: int
    message: str
    hint: str = ""

    def sort_key(self) -> tuple:
        return (self.path, self.line, self.rule)


@dataclass
class FileChange:
    """The added lines of one file, plus its full content when git can give it.

    `added` holds (line number in the new file, line text without the leading '+').
    `content` is the whole new version of the file, which the AST-based rules need
    in order to see the context around an added line. It is None for files git
    cannot show (for example a file staged as deleted).
    """

    path: str
    added: list[tuple[int, str]] = field(default_factory=list)
    content: str | None = None

    @property
    def added_lines(self) -> set[int]:
        return {line for line, _ in self.added}

    def is_python(self) -> bool:
        return self.path.endswith(".py")

    def is_js_like(self) -> bool:
        return self.path.endswith((".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"))
