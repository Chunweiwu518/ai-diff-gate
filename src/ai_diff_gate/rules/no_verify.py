"""Committed instructions that skip the project's own safety checks.

A script or CI step that skips commit hooks disables every check the team
agreed on, and skipping commit signing quietly drops provenance. Both are
sometimes needed interactively; neither belongs in a committed file.

Flags matched: the hook-skipping and signing-skipping flags of `git commit`,
plus the SKIP environment variable used by pre-commit.
"""

from __future__ import annotations

import re

from ..models import FileChange, Finding, Severity

RULE = "no-verify"

_FLAGS = re.compile(r"--no-verify\b|--no-gpg-sign\b|\bSKIP=[A-Za-z0-9_,-]+")  # ai-diff-gate: ignore[no-verify]

HINT = "hook 失敗要修根本原因，不要繞過；本機臨時需要就手動下指令，別寫進檔案"


def check(change: FileChange, severity: Severity, ctx=None) -> list[Finding]:
    findings = []
    for line_no, text in change.added:
        match = _FLAGS.search(text)
        if match:
            findings.append(
                Finding(
                    rule=RULE,
                    severity=severity,
                    path=change.path,
                    line=line_no,
                    message=f"'{match.group(0)}' 會跳過專案的檢查",
                    hint=HINT,
                )
            )
    return findings
