# ai-diff-gate: ignore-file[leftover-debug] 本檔存放刻意留下的除錯樣本，作為規則的測試素材
import pytest

from ai_diff_gate.models import Severity
from ai_diff_gate.rules import leftover_debug

WARN = Severity.WARN


@pytest.mark.parametrize(
    "line",
    [
        "    breakpoint()",
        "    import pdb; pdb.set_trace()",
        "  console.log(user)",
        "    print(payload)",
        "    # TODO: 記得補上重試",
        "    // FIXME broken on Safari",
    ],
)
def test_flags_debug_leftovers(change, line):
    findings = leftover_debug.check(change("src/api.py", line + "\n"), WARN)
    assert len(findings) == 1, line


def test_allows_print_in_cli(change):
    """A command line tool is supposed to print."""
    assert leftover_debug.check(change("src/ai_diff_gate/cli.py", "    print(output)\n"), WARN) == []


def test_flags_print_in_service_code(change):
    findings = leftover_debug.check(change("src/service/orders.py", "    print(order)\n"), WARN)
    assert len(findings) == 1
    assert "logging" in findings[0].hint


def test_allows_ordinary_code(change):
    source = "def total(items):\n    return sum(i.price for i in items)\n"
    assert leftover_debug.check(change("src/orders.py", source), WARN) == []


def test_one_finding_per_line(change):
    source = "    print(x); console.log(x)\n"
    assert len(leftover_debug.check(change("src/a.ts", source), WARN)) == 1


@pytest.mark.parametrize("path", ["README.md", "docs/guide.rst", "notes.txt", "docs/a.adoc"])
def test_prose_files_are_skipped(change, path):
    """文件本來就會引用 breakpoint()、console.log、TODO 這些字。"""
    source = "說明：不要把 breakpoint() 或 console.log 留在程式碼裡，也不要留 TODO。\n"
    assert leftover_debug.check(change(path, source), WARN) == []


def test_code_files_are_still_checked(change):
    source = "    breakpoint()\n"
    assert len(leftover_debug.check(change("src/a.py", source), WARN)) == 1
