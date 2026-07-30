"""Debug scaffolding and unfinished notes that were meant to be temporary.

A breakpoint left in a commit blocks a deploy. A print in a request handler
fills the log with noise. A to-do note with no owner never gets done. None of
these are worth failing a build over on their own, so they default to a warning.
"""

from __future__ import annotations

import re

from ..models import FileChange, Finding, Severity

RULE = "leftover-debug"

_PATTERNS: list[tuple[re.Pattern[str], str, str]] = [
    (
        re.compile(r"\b(?:breakpoint\(\)|pdb\.set_trace\(\)|debugger\b)"),  # ai-diff-gate: ignore[leftover-debug]
        "除錯中斷點留在程式碼裡",
        "移除，否則執行到這裡會停住",
    ),
    (
        re.compile(r"\bconsole\.(?:log|debug|dir)\s*\("),
        "console 除錯輸出",
        "改用專案的 logger，或直接刪掉",
    ),
    (
        re.compile(r"^\s*print\s*\("),
        "print 除錯輸出",
        "改用 logging，print 在服務裡不會進 log 系統",
    ),
    (
        re.compile(r"\b(?:TODO|FIXME|XXX|HACK)\b"),  # ai-diff-gate: ignore[leftover-debug]
        "未完成的註記",
        "做完再 commit，或把它變成 issue 並寫上編號",
    ),
]

# CLI tools and scripts legitimately print.
_PRINT_OK = re.compile(r"(?:^|/)(?:cli|__main__|manage|setup|conftest|report)\.py$")

# Prose quotes these tokens for a living; flagging documentation is noise.
_PROSE = (".md", ".rst", ".txt", ".adoc")


def check(change: FileChange, severity: Severity, ctx=None) -> list[Finding]:
    if change.path.lower().endswith(_PROSE):
        return []

    findings: list[Finding] = []
    print_allowed = bool(_PRINT_OK.search(change.path.replace("\\", "/")))

    for line_no, text in change.added:
        for pattern, message, hint in _PATTERNS:
            if not pattern.search(text):
                continue
            if message == "print 除錯輸出" and print_allowed:
                continue
            findings.append(
                Finding(
                    rule=RULE,
                    severity=severity,
                    path=change.path,
                    line=line_no,
                    message=message,
                    hint=hint,
                )
            )
            break

    return findings
