"""檔案層級豁免，給「整個檔案就是規則樣本」的情況用。"""
# ai-diff-gate: ignore-file[leftover-debug] 本檔的 to-do 字樣是規則樣本

from ai_diff_gate.config import Config
from ai_diff_gate.engine import file_suppressions, run

SECRET = 'API_KEY = "9f2c81ba4d7e0356"'  # ai-diff-gate: ignore[hardcoded-secret]


def rules_found(change_obj):
    return {f.rule for f in run([change_obj], Config())}


def test_ignore_file_silences_the_named_rule(change):
    source = f"# ai-diff-gate: ignore-file[hardcoded-secret] 樣本檔\n{SECRET}\n"
    assert rules_found(change("tests/samples.py", source)) == set()


def test_ignore_file_leaves_other_rules_on(change):
    source = f"# ai-diff-gate: ignore-file[hardcoded-secret]\n{SECRET}  # TODO\n"
    assert rules_found(change("tests/samples.py", source)) == {"leftover-debug"}


def test_bare_ignore_file_silences_everything(change):
    source = f"# ai-diff-gate: ignore-file\n{SECRET}  # TODO\n"
    assert rules_found(change("tests/samples.py", source)) == set()


def test_directive_must_be_in_the_header(change):
    filler = "\n".join(f"X{i} = {i}" for i in range(25))
    source = f"{filler}\n# ai-diff-gate: ignore-file[hardcoded-secret]\n{SECRET}\n"
    assert rules_found(change("tests/samples.py", source)) == {"hardcoded-secret"}


def test_file_suppressions_returns_none_without_a_directive(change):
    assert file_suppressions(change("src/a.py", "A = 1\n")) is None


def test_line_level_ignore_is_not_confused_with_ignore_file(change):
    """`ignore` 只關那一行，不能被誤讀成整檔豁免。"""
    source = f"# ai-diff-gate: ignore\n{SECRET}\n"
    assert rules_found(change("src/a.py", source)) == {"hardcoded-secret"}
