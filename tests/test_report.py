import json

from ai_diff_gate.models import Finding, Severity
from ai_diff_gate.report import as_github, as_json, as_text

FINDINGS = [
    Finding("hardcoded-secret", Severity.ERROR, "src/c.py", 4, "key 被寫死", "移到環境變數"),
    Finding("leftover-debug", Severity.WARN, "src/d.py", 9, "未完成的註記", "做完再 commit"),
]


def test_text_lists_every_finding():
    out = as_text(FINDINGS)
    assert "src/c.py:4" in out
    assert "src/d.py:9" in out
    assert "error 1" in out and "warn 1" in out


def test_text_when_clean():
    assert "沒有發現問題" in as_text([])


def test_text_colour_only_when_asked():
    assert "\033[" not in as_text(FINDINGS)
    assert "\033[" in as_text(FINDINGS, colour=True)


def test_json_is_machine_readable():
    payload = json.loads(as_json(FINDINGS))
    assert payload["summary"] == {"total": 2, "error": 1, "warn": 1}
    assert payload["findings"][0]["rule"] == "hardcoded-secret"
    assert payload["findings"][0]["line"] == 4


def test_json_when_clean():
    payload = json.loads(as_json([]))
    assert payload["summary"]["total"] == 0
    assert payload["findings"] == []


def test_github_annotations():
    lines = as_github(FINDINGS).splitlines()
    assert lines[0].startswith("::error file=src/c.py,line=4,title=hardcoded-secret::")
    assert lines[1].startswith("::warning file=src/d.py,line=9,")
