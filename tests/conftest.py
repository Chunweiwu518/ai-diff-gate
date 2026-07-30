from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from ai_diff_gate.models import FileChange


@pytest.fixture
def change():
    """Build a FileChange as if every line of `source` had just been added."""

    def _make(path: str, source: str, added: list[int] | None = None) -> FileChange:
        lines = source.splitlines()
        if added is None:
            pairs = [(i, text) for i, text in enumerate(lines, start=1)]
        else:
            pairs = [(i, lines[i - 1]) for i in added]
        return FileChange(path=path, added=pairs, content=source)

    return _make


class GitRepo:
    """A throwaway repository the tests can stage real changes in."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def run(self, *args: str) -> str:
        proc = subprocess.run(
            ["git", *args],
            cwd=self.path,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        assert proc.returncode == 0, proc.stderr
        return proc.stdout

    def __truediv__(self, other: str) -> Path:
        return self.path / other

    def __fspath__(self) -> str:
        return str(self.path)


@pytest.fixture
def git_repo(tmp_path: Path) -> GitRepo:
    """A real repository with one commit, so diff parsing is tested for real."""
    repo = GitRepo(tmp_path)
    repo.run("init", "-q")
    repo.run("config", "user.email", "test@example.com")
    repo.run("config", "user.name", "test")
    repo.run("config", "commit.gpgsign", "false")
    (tmp_path / "README.md").write_text("start\n", encoding="utf-8")
    repo.run("add", "README.md")
    repo.run("commit", "-qm", "initial")
    return repo
