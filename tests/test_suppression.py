"""行內豁免：有時候那行程式碼就是規則的測試素材或刻意為之。"""
# ai-diff-gate: ignore-file[hardcoded-secret, leftover-debug] 本檔用假金鑰與 to-do 樣本驗證豁免機制

from ai_diff_gate.config import Config
from ai_diff_gate.engine import run


def rules_found(change_obj):
    return {f.rule for f in run([change_obj], Config())}


def test_bare_ignore_silences_the_line(change):
    line = 'API_KEY = "9f2c81ba4d7e0356"  # ai-diff-gate: ignore\n'
    assert rules_found(change("src/c.py", line)) == set()


def test_named_ignore_silences_only_that_rule(change):
    line = 'API_KEY = "9f2c81ba4d7e0356"  # TODO 換掉  # ai-diff-gate: ignore[hardcoded-secret]\n'
    assert rules_found(change("src/c.py", line)) == {"leftover-debug"}


def test_named_ignore_accepts_several_rules(change):
    line = 'API_KEY = "9f2c81ba4d7e0356"  # TODO  # ai-diff-gate: ignore[hardcoded-secret, leftover-debug]\n'
    assert rules_found(change("src/c.py", line)) == set()


def test_ignore_for_another_rule_does_not_silence_this_one(change):
    line = 'API_KEY = "9f2c81ba4d7e0356"  # ai-diff-gate: ignore[leftover-debug]\n'
    assert rules_found(change("src/c.py", line)) == {"hardcoded-secret"}


def test_js_comment_style_works(change):
    line = "const key = 'aG9sZG9udGlnaHQxMjM0';  // ai-diff-gate: ignore\n"
    assert rules_found(change("web/c.ts", line)) == set()


def test_ignore_applies_to_ast_based_rules(change):
    source = (
        "def pay():\n"
        "    try:\n"
        "        charge()\n"
        "    except Exception:  # ai-diff-gate: ignore[silent-except]\n"
        "        pass\n"
    )
    assert "silent-except" not in rules_found(change("src/pay.py", source))


def test_without_ignore_the_same_line_is_reported(change):
    line = 'API_KEY = "9f2c81ba4d7e0356"\n'
    assert rules_found(change("src/c.py", line)) == {"hardcoded-secret"}
