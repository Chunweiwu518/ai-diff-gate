"""A new public function that no test in the same change mentions.

This is the cheapest possible proxy for "did anyone verify this". It does not
measure coverage and it does not need to run the test suite: it only asks
whether the name shows up in a test file that is part of the same change.

Private helpers (leading underscore), dunder methods and property-like
one-liners are skipped, and so are files that look like tests themselves.
"""

from __future__ import annotations

import ast
import re

from ..models import FileChange, Finding, Severity

RULE = "untested-function"

_TEST_PATH = re.compile(r"(?:^|/)(?:tests?/|test_[^/]*$|[^/]*_test\.py$|.*\.spec\.[jt]sx?$)")

HINT = "先寫一個會失敗的測試，看到它紅，再讓實作把它變綠"


def is_test_path(path: str) -> bool:
    return bool(_TEST_PATH.search(path.replace("\\", "/")))


def _new_public_functions(change: FileChange) -> list[tuple[int, str]]:
    if not change.content:
        return []
    try:
        tree = ast.parse(change.content)
    except SyntaxError:
        return []

    touched = change.added_lines
    found: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if node.name.startswith("_"):
            continue
        if node.lineno not in touched:
            continue
        found.append((node.lineno, node.name))
    return found


def check(change: FileChange, severity: Severity, ctx=None) -> list[Finding]:
    if not change.is_python() or is_test_path(change.path):
        return []

    test_text = ""
    if ctx is not None:
        test_text = "\n".join(
            other.content or ""
            for other in ctx.changes
            if is_test_path(other.path)
        )

    findings = []
    for line_no, name in _new_public_functions(change):
        if name and re.search(rf"\b{re.escape(name)}\b", test_text):
            continue
        findings.append(
            Finding(
                rule=RULE,
                severity=severity,
                path=change.path,
                line=line_no,
                message=f"新增 {name}() 但這次變更沒有測試提到它",
                hint=HINT,
            )
        )
    return findings
