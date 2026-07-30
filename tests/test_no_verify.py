# ai-diff-gate: ignore-file[no-verify] 本檔存放跳過檢查的指令樣本，作為規則的測試素材
from ai_diff_gate.models import Severity
from ai_diff_gate.rules import no_verify

ERROR = Severity.ERROR


def test_flags_no_verify_in_script(change):
    findings = no_verify.check(change("scripts/push.sh", 'git commit --no-verify -m "wip"\n'), ERROR)
    assert len(findings) == 1
    assert findings[0].rule == "no-verify"


def test_flags_unsigned_commit(change):
    assert len(no_verify.check(change("Makefile", "\tgit commit --no-gpg-sign -m x\n"), ERROR)) == 1


def test_flags_skipped_hooks(change):
    assert len(no_verify.check(change("ci.yml", "  run: SKIP=ruff,mypy pre-commit run\n"), ERROR)) == 1


def test_allows_normal_commit(change):
    assert no_verify.check(change("scripts/push.sh", 'git commit -m "fix"\n'), ERROR) == []
