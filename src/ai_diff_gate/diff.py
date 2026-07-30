"""Read changed lines out of git.

Two modes:

- staged (default): what `git commit` is about to record.
- a revision range, e.g. `origin/main...HEAD`, which is what CI usually wants.

Only added lines are collected. Deleted lines cannot contain a new problem, and
looking at whole files would flag code the author did not touch.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from .models import FileChange

_HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")
_NEW_PATH = re.compile(r"^\+\+\+ (?:b/)?(.*)$")


class GitError(RuntimeError):
    pass


def _git(args: list[str], cwd: Path | None = None) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        raise GitError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc.stdout


def repo_root(cwd: Path | None = None) -> Path:
    return Path(_git(["rev-parse", "--show-toplevel"], cwd).strip())


def _diff_args(rev: str | None) -> list[str]:
    base = ["diff", "--unified=0", "--no-color", "--diff-filter=ACMR"]
    if rev:
        return [*base, rev]
    return [*base, "--cached"]


def _read_content(path: str, rev: str | None, cwd: Path | None) -> str | None:
    """Full new version of the file, as git sees it."""
    spec = f"{rev.split('...')[-1] or 'HEAD'}:{path}" if rev else f":{path}"
    try:
        return _git(["show", spec], cwd)
    except GitError:
        # New file in the working tree that is not in the object store yet,
        # or a binary blob. Fall back to the file on disk.
        try:
            root = cwd or repo_root(cwd)
            return (root / path).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return None


def parse_diff(text: str) -> list[FileChange]:
    """Turn `git diff --unified=0` output into FileChange objects."""
    changes: list[FileChange] = []
    current: FileChange | None = None
    line_no = 0

    for raw in text.splitlines():
        new_path = _NEW_PATH.match(raw)
        if new_path:
            path = new_path.group(1)
            current = None if path == "/dev/null" else FileChange(path=path)
            if current is not None:
                changes.append(current)
            continue

        if raw.startswith("---") or raw.startswith("diff --git"):
            continue

        hunk = _HUNK.match(raw)
        if hunk:
            line_no = int(hunk.group(1))
            continue

        if current is None:
            continue

        if raw.startswith("+"):
            current.added.append((line_no, raw[1:]))
            line_no += 1

    return changes


def collect(rev: str | None = None, cwd: Path | None = None) -> list[FileChange]:
    """Collect added lines (and full file content) for the requested change set."""
    changes = parse_diff(_git(_diff_args(rev), cwd))
    for change in changes:
        change.content = _read_content(change.path, rev, cwd)
    return changes


def collect_files(paths: list[str], cwd: Path | None = None) -> list[FileChange]:
    """Treat whole files as if every line were added. Useful for a one-off audit."""
    root = cwd or Path.cwd()
    changes = []
    for path in paths:
        try:
            content = (root / path).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        added = [(i, text) for i, text in enumerate(content.splitlines(), start=1)]
        changes.append(FileChange(path=path, added=added, content=content))
    return changes
