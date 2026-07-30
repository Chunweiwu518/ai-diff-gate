"""Turn findings into something a person or a CI system can read."""

from __future__ import annotations

import json

from .models import Finding, Severity

_LABEL = {Severity.ERROR: "ERROR", Severity.WARN: "WARN "}


def as_text(findings: list[Finding], colour: bool = False) -> str:
    if not findings:
        return "ai-diff-gate: 沒有發現問題"

    red, yellow, dim, reset = ("\033[31m", "\033[33m", "\033[2m", "\033[0m") if colour else ("", "", "", "")
    lines = []
    for f in findings:
        tint = red if f.severity is Severity.ERROR else yellow
        lines.append(f"{f.path}:{f.line}  {tint}{_LABEL[f.severity]}{reset}  {f.rule}")
        lines.append(f"    {f.message}")
        if f.hint:
            lines.append(f"    {dim}修法：{f.hint}{reset}")

    errors = sum(1 for f in findings if f.severity is Severity.ERROR)
    warns = len(findings) - errors
    lines.append("")
    lines.append(f"共 {len(findings)} 項（error {errors}、warn {warns}）")
    return "\n".join(lines)


def as_json(findings: list[Finding]) -> str:
    payload = {
        "summary": {
            "total": len(findings),
            "error": sum(1 for f in findings if f.severity is Severity.ERROR),
            "warn": sum(1 for f in findings if f.severity is Severity.WARN),
        },
        "findings": [
            {
                "rule": f.rule,
                "severity": f.severity.value,
                "path": f.path,
                "line": f.line,
                "message": f.message,
                "hint": f.hint,
            }
            for f in findings
        ],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def as_github(findings: list[Finding]) -> str:
    """GitHub Actions workflow commands, so findings appear on the diff."""
    out = []
    for f in findings:
        kind = "error" if f.severity is Severity.ERROR else "warning"
        message = f.message if not f.hint else f"{f.message} / {f.hint}"
        out.append(f"::{kind} file={f.path},line={f.line},title={f.rule}::{message}")
    return "\n".join(out)


FORMATTERS = {"text": as_text, "json": as_json, "github": as_github}
