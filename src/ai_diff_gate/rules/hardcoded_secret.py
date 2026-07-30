"""A credential written straight into the source.

Two ways to spot one:

1. A name that looks like a secret assigned a plain string literal.
2. A token shape that only ever belongs to a real credential
   (AWS access key ids, GitHub tokens, OpenAI style keys, private key headers).

Reading from the environment, empty strings and obvious placeholders are fine.
"""

from __future__ import annotations

import re

from ..models import FileChange, Finding, Severity

RULE = "hardcoded-secret"

_SECRET_NAME = re.compile(
    r"""(?ix)
    \b(
        api[_-]?key | apikey | secret | password | passwd | pwd |
        access[_-]?token | auth[_-]?token | private[_-]?key | client[_-]?secret
    )\b
    \s*[:=]\s*
    (?P<quote>['"])(?P<value>[^'"]{8,})(?P=quote)
    """
)

_TOKEN_SHAPES = [
    (re.compile(r"AKIA[0-9A-Z]{16}"), "AWS access key id"),
    (re.compile(r"gh[pousr]_[A-Za-z0-9]{22,}"), "GitHub token"),
    (re.compile(r"sk-[A-Za-z0-9_-]{20,}"), "OpenAI 樣式的 API key"),
    (re.compile(r"xox[abposr]-[A-Za-z0-9-]{10,}"), "Slack token"),
    (re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"), "私鑰內容"),
]

_PLACEHOLDER = re.compile(
    r"""(?ix)
    ^(
        x{3,} | \.{3,} | changeme | your[_-].* | <.*> | \$\{.*\} | .*example.* |
        .*placeholder.* | .*dummy.* | .*todo.* | \*{3,}
    )$
    """
)

_FROM_ENV = re.compile(
    r"(?i)(os\.environ|os\.getenv|process\.env|getenv|dotenv|config\(|settings\.)"
)

HINT = "移到環境變數或 .env（並確認 .env 在 .gitignore 裡）；若已經 commit 過就要作廢重發"


def _looks_real(value: str) -> bool:
    if _PLACEHOLDER.match(value.strip()):
        return False
    # A value with no variety is almost certainly a stand-in ("aaaaaaaa").
    return len(set(value)) >= 5


def check(change: FileChange, severity: Severity, ctx=None) -> list[Finding]:
    findings: list[Finding] = []

    for line_no, text in change.added:
        stripped = text.strip()
        if stripped.startswith(("#", "//", "*")):
            continue

        for pattern, label in _TOKEN_SHAPES:
            if pattern.search(text):
                findings.append(
                    Finding(
                        rule=RULE,
                        severity=severity,
                        path=change.path,
                        line=line_no,
                        message=f"這行看起來含有{label}",
                        hint=HINT,
                    )
                )
                break
        else:
            match = _SECRET_NAME.search(text)
            if match and not _FROM_ENV.search(text) and _looks_real(match.group("value")):
                findings.append(
                    Finding(
                        rule=RULE,
                        severity=severity,
                        path=change.path,
                        line=line_no,
                        message=f"'{match.group(1)}' 被寫成字面值",
                        hint=HINT,
                    )
                )

    return findings
