# ai-diff-gate: ignore-file[hardcoded-secret, leftover-debug] 本檔用假金鑰與 to-do 樣本驗證引擎
import pytest

from ai_diff_gate.config import Config, load
from ai_diff_gate.engine import exit_code, run
from ai_diff_gate.models import Finding, Severity


def test_error_fails_and_warning_does_not(change):
    secret = change("src/c.py", 'API_KEY = "9f2c81ba4d7e0356"\n')
    todo = change("src/d.py", "# TODO later\n")

    findings = run([secret, todo], Config())
    rules = {f.rule for f in findings}
    assert rules == {"hardcoded-secret", "leftover-debug"}
    assert exit_code(findings) == 1

    warn_only = [f for f in findings if f.severity is Severity.WARN]
    assert exit_code(warn_only) == 0
    assert exit_code(warn_only, strict=True) == 1


def test_findings_are_sorted(change):
    a = change("src/z.py", "# TODO\n")
    b = change("src/a.py", "# FIXME\n")
    paths = [f.path for f in run([a, b], Config())]
    assert paths == sorted(paths)


def test_rule_can_be_switched_off(change):
    config = Config(severities={"leftover-debug": "off"})
    assert run([change("src/d.py", "# TODO\n")], config) == []


def test_severity_can_be_raised(change):
    config = Config(severities={"leftover-debug": "error"})
    findings = run([change("src/d.py", "# TODO\n")], config)
    assert findings[0].severity is Severity.ERROR
    assert exit_code(findings) == 1


def test_excluded_paths_are_skipped(change):
    config = Config(exclude=["vendor/"])
    assert run([change("vendor/lib.py", "# TODO\n")], config) == []


def test_unknown_severity_is_rejected():
    with pytest.raises(ValueError, match="expected error, warn or off"):
        Config(severities={"leftover-debug": "loud"}).severity_of("leftover-debug")


def test_config_defaults_when_no_pyproject(tmp_path):
    config = load(tmp_path)
    assert config.severity_of("silent-except") is Severity.ERROR
    assert config.severity_of("leftover-debug") is Severity.WARN


def test_config_read_from_pyproject(tmp_path):
    (tmp_path / "pyproject.toml").write_text(
        '[tool.ai_diff_gate]\nexclude = ["legacy/"]\n\n'
        '[tool.ai_diff_gate.rules]\nleftover-debug = "off"\n',
        encoding="utf-8",
    )
    config = load(tmp_path)
    assert config.severity_of("leftover-debug") is None
    assert config.is_excluded("legacy/old.py")
    assert not config.is_excluded("src/new.py")


def test_broken_pyproject_raises(tmp_path):
    (tmp_path / "pyproject.toml").write_text("[tool.ai_diff_gate\n", encoding="utf-8")
    with pytest.raises(ValueError, match="cannot read"):
        load(tmp_path)


def test_exit_code_clean():
    assert exit_code([]) == 0
    assert exit_code([], strict=True) == 0


def test_finding_sort_key_is_stable():
    f = Finding("r", Severity.WARN, "a.py", 3, "m")
    assert f.sort_key() == ("a.py", 3, "r")
