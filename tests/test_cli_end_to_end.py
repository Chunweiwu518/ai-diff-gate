"""End to end: a real git repository, real staged changes, the real CLI."""
# ai-diff-gate: ignore-file[hardcoded-secret, leftover-debug] 本檔把假金鑰與 to-do 樣本寫進暫存的測試 repo

from __future__ import annotations

import json

from ai_diff_gate.cli import main


def stage(repo, path: str, source: str) -> None:
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(source, encoding="utf-8")
    repo.run("add", path)


def test_clean_change_passes(git_repo, monkeypatch, capsys):
    monkeypatch.chdir(git_repo)
    stage(git_repo, "src/total.py", "def total(items):\n    return sum(items)\n")
    stage(git_repo, "tests/test_total.py", "from src.total import total\n\n\ndef test_total():\n    assert total([1]) == 1\n")

    assert main([]) == 0
    assert "沒有發現問題" in capsys.readouterr().out


def test_secret_blocks_the_commit(git_repo, monkeypatch, capsys):
    monkeypatch.chdir(git_repo)
    stage(git_repo, "src/conf.py", 'API_KEY = "9f2c81ba4d7e0356"\n')

    assert main([]) == 1
    out = capsys.readouterr().out
    assert "hardcoded-secret" in out
    assert "src/conf.py:1" in out


def test_silent_except_blocks_the_commit(git_repo, monkeypatch, capsys):
    monkeypatch.chdir(git_repo)
    stage(git_repo, "src/pay.py", "def pay():\n    try:\n        charge()\n    except Exception:\n        pass\n")

    assert main([]) == 1
    assert "silent-except" in capsys.readouterr().out


def test_warning_alone_does_not_block(git_repo, monkeypatch, capsys):
    monkeypatch.chdir(git_repo)
    stage(git_repo, "src/note.py", "VALUE = 1  # TODO tidy up\n")

    assert main([]) == 0
    assert "leftover-debug" in capsys.readouterr().out


def test_strict_makes_warnings_block(git_repo, monkeypatch, capsys):
    monkeypatch.chdir(git_repo)
    stage(git_repo, "src/note.py", "VALUE = 1  # TODO tidy up\n")

    assert main(["--strict"]) == 1
    capsys.readouterr()


def test_json_output(git_repo, monkeypatch, capsys):
    monkeypatch.chdir(git_repo)
    stage(git_repo, "src/conf.py", 'API_KEY = "9f2c81ba4d7e0356"\n')

    assert main(["--format", "json"]) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["summary"]["error"] == 1
    assert payload["findings"][0]["path"] == "src/conf.py"


def test_github_output(git_repo, monkeypatch, capsys):
    monkeypatch.chdir(git_repo)
    stage(git_repo, "src/conf.py", 'API_KEY = "9f2c81ba4d7e0356"\n')

    assert main(["--format", "github"]) == 1
    assert capsys.readouterr().out.startswith("::error file=src/conf.py")


def test_rev_range(git_repo, monkeypatch, capsys):
    monkeypatch.chdir(git_repo)
    stage(git_repo, "src/conf.py", 'API_KEY = "9f2c81ba4d7e0356"\n')
    git_repo.run("commit", "-qm", "add config")

    assert main(["--rev", "HEAD~1...HEAD"]) == 1
    assert "hardcoded-secret" in capsys.readouterr().out


def test_files_mode_scans_whole_file(git_repo, monkeypatch, capsys):
    monkeypatch.chdir(git_repo)
    (git_repo / "loose.py").write_text('API_KEY = "9f2c81ba4d7e0356"\n', encoding="utf-8")

    assert main(["--files", "loose.py"]) == 1
    assert "loose.py:1" in capsys.readouterr().out


def test_config_can_disable_a_rule(git_repo, monkeypatch, capsys):
    monkeypatch.chdir(git_repo)
    (git_repo / "pyproject.toml").write_text(
        '[tool.ai_diff_gate.rules]\nhardcoded-secret = "off"\n', encoding="utf-8"
    )
    git_repo.run("add", "pyproject.toml")
    stage(git_repo, "src/conf.py", 'API_KEY = "9f2c81ba4d7e0356"\n')

    assert main([]) == 0
    capsys.readouterr()


def test_outside_a_repository(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main([]) == 2
    assert "不是 git repository" in capsys.readouterr().err
