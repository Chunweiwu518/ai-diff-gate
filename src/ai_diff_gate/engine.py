"""Run every enabled rule over a set of file changes."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .config import Config
from .models import FileChange, Finding, Severity
from .rules import ALL

# 行內豁免：`# ai-diff-gate: ignore` 關掉整行，
# `# ai-diff-gate: ignore[rule-a, rule-b]` 只關掉指定規則。
_IGNORE = re.compile(
    r"(?:#|//|/\*)\s*ai-diff-gate:\s*ignore(?:\[(?P<rules>[a-z0-9,\s-]+)\])?(?!-file)"
)

# 檔案層級豁免，寫在檔案開頭 20 行內。給「整個檔案就是規則樣本」的情況用，
# 例如規則自己的測試檔。
_IGNORE_FILE = re.compile(
    r"(?:#|//|/\*)\s*ai-diff-gate:\s*ignore-file(?:\[(?P<rules>[a-z0-9,\s-]+)\])?"
)
_HEADER_LINES = 20


@dataclass
class Context:
    """Everything a rule may need beyond the file it is looking at."""

    changes: list[FileChange]
    config: Config


def _line_text(change: FileChange, line: int) -> str:
    for line_no, text in change.added:
        if line_no == line:
            return text
    if change.content:
        lines = change.content.splitlines()
        if 1 <= line <= len(lines):
            return lines[line - 1]
    return ""


def _matches(match: re.Match[str] | None, rule: str) -> bool:
    if match is None:
        return False
    rules = match.group("rules")
    if not rules:
        return True
    return rule in {name.strip() for name in rules.split(",")}


def file_suppressions(change: FileChange) -> re.Match[str] | None:
    """The ignore-file directive in the file header, if there is one."""
    if not change.content:
        return None
    for line in change.content.splitlines()[:_HEADER_LINES]:
        match = _IGNORE_FILE.search(line)
        if match:
            return match
    return None


def _is_suppressed(change: FileChange, finding: Finding, file_match=None) -> bool:
    if _matches(file_match, finding.rule):
        return True
    return _matches(_IGNORE.search(_line_text(change, finding.line)), finding.rule)


def run(changes: list[FileChange], config: Config) -> list[Finding]:
    kept = [change for change in changes if not config.is_excluded(change.path)]
    ctx = Context(changes=kept, config=config)

    findings: list[Finding] = []
    for change in kept:
        file_match = file_suppressions(change)
        for rule in ALL:
            severity = config.severity_of(rule.RULE)
            if severity is None:
                continue
            findings.extend(
                finding
                for finding in rule.check(change, severity, ctx)
                if not _is_suppressed(change, finding, file_match)
            )

    return sorted(findings, key=Finding.sort_key)


def exit_code(findings: list[Finding], strict: bool = False) -> int:
    """0 when nothing blocks the commit, 1 when something does."""
    if strict:
        return 1 if findings else 0
    return 1 if any(f.severity is Severity.ERROR for f in findings) else 0
