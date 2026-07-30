"""A caught exception that is thrown away.

    try:
        charge(order)
    except Exception:
        pass

The call site cannot tell the difference between success and failure, so the
next bug in charge() fails silently and nobody finds out. The fix is almost
always one line: log it, or let it propagate.

Python is checked with the AST so that indentation and comments do not matter.
JavaScript and TypeScript get a narrower regex check for an empty catch block.
"""

from __future__ import annotations

import ast
import re

from ..models import FileChange, Finding, Severity

RULE = "silent-except"

_EMPTY_CATCH = re.compile(r"catch\s*(\([^)]*\))?\s*\{\s*\}")

HINT = "改成 logger.warning(f\"...: {e}\") 或讓例外往上拋，不要吞掉"


def _handler_is_empty(handler: ast.ExceptHandler) -> bool:
    if len(handler.body) != 1:
        return False
    only = handler.body[0]
    if isinstance(only, ast.Pass):
        return True
    # `except X: ...` — an ellipsis body is just as silent as pass.
    return (
        isinstance(only, ast.Expr)
        and isinstance(only.value, ast.Constant)
        and only.value.value is Ellipsis
    )


def _handler_lines(handler: ast.ExceptHandler) -> set[int]:
    lines = {handler.lineno}
    for node in ast.walk(handler):
        if hasattr(node, "lineno"):
            lines.add(node.lineno)
    return lines


def check(change: FileChange, severity: Severity, ctx=None) -> list[Finding]:
    findings: list[Finding] = []

    if change.is_python() and change.content:
        try:
            tree = ast.parse(change.content)
        except SyntaxError:
            return findings
        touched = change.added_lines
        for node in ast.walk(tree):
            if not isinstance(node, ast.ExceptHandler) or not _handler_is_empty(node):
                continue
            # Only report handlers this change actually introduced or edited.
            if not (_handler_lines(node) & touched):
                continue
            findings.append(
                Finding(
                    rule=RULE,
                    severity=severity,
                    path=change.path,
                    line=node.lineno,
                    message="例外被吞掉，呼叫端無法分辨成功與失敗",
                    hint=HINT,
                )
            )

    if change.is_js_like():
        for line_no, text in change.added:
            if _EMPTY_CATCH.search(text):
                findings.append(
                    Finding(
                        rule=RULE,
                        severity=severity,
                        path=change.path,
                        line=line_no,
                        message="catch 區塊是空的，錯誤會無聲消失",
                        hint="至少 console.error(err) 或往上 throw",
                    )
                )

    return findings
