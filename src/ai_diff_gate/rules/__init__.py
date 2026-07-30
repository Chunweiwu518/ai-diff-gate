"""Rule registry.

A rule is a module with a module-level RULE name and a
`check(change, severity, ctx) -> list[Finding]` function. Adding a rule means
writing one module and adding it here.
"""

from __future__ import annotations

from types import ModuleType

from . import (
    hardcoded_secret,
    leftover_debug,
    no_verify,
    silent_except,
    untested_function,
)

ALL: tuple[ModuleType, ...] = (
    silent_except,
    hardcoded_secret,
    no_verify,
    leftover_debug,
    untested_function,
)

BY_NAME: dict[str, ModuleType] = {module.RULE: module for module in ALL}

__all__ = ["ALL", "BY_NAME"]
