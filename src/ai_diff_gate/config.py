"""Configuration, read from pyproject.toml under [tool.ai_diff_gate].

Everything has a default, so the tool runs with no config at all.

    [tool.ai_diff_gate]
    exclude = ["migrations/", "vendor/"]

    [tool.ai_diff_gate.rules]
    leftover-debug = "off"      # "error" | "warn" | "off"
    untested-function = "error"
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from .models import Severity

DEFAULT_SEVERITIES: dict[str, str] = {
    "silent-except": "error",
    "hardcoded-secret": "error",
    "no-verify": "error",
    "leftover-debug": "warn",
    "untested-function": "warn",
}

DEFAULT_EXCLUDE: list[str] = [
    ".venv/",
    "venv/",
    "node_modules/",
    "dist/",
    "build/",
    "migrations/",
    "__pycache__/",
]


@dataclass
class Config:
    severities: dict[str, str] = field(default_factory=lambda: dict(DEFAULT_SEVERITIES))
    exclude: list[str] = field(default_factory=lambda: list(DEFAULT_EXCLUDE))

    def severity_of(self, rule: str) -> Severity | None:
        """None means the rule is switched off."""
        value = self.severities.get(rule, DEFAULT_SEVERITIES.get(rule, "warn"))
        if value == "off":
            return None
        if value not in ("error", "warn"):
            raise ValueError(
                f"rule '{rule}' has severity '{value}'; expected error, warn or off"
            )
        return Severity(value)

    def is_excluded(self, path: str) -> bool:
        normalised = path.replace("\\", "/")
        return any(pattern in normalised for pattern in self.exclude)


def load(root: Path | None = None) -> Config:
    root = root or Path.cwd()
    pyproject = root / "pyproject.toml"
    if not pyproject.is_file():
        return Config()

    try:
        data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, OSError) as exc:
        raise ValueError(f"cannot read {pyproject}: {exc}") from exc

    section = data.get("tool", {}).get("ai_diff_gate", {})
    config = Config()
    config.severities.update(section.get("rules", {}))
    if "exclude" in section:
        config.exclude = list(section["exclude"])
    return config
