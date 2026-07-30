"""The git-facing layer and the small helpers the rest of the code leans on."""

from __future__ import annotations

from pathlib import Path

import pytest

from ai_diff_gate.cli import build_parser
from ai_diff_gate.diff import GitError, collect, collect_files, repo_root
from ai_diff_gate.models import FileChange
from ai_diff_gate.rules.untested_function import is_test_path


def test_repo_root_finds_the_repository(git_repo):
    assert repo_root(git_repo.path) == git_repo.path.resolve()


def test_repo_root_outside_a_repository(tmp_path: Path):
    with pytest.raises(GitError):
        repo_root(tmp_path)


def test_collect_reads_staged_lines_and_content(git_repo):
    target = git_repo / "src" / "app.py"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("def handler():\n    return 1\n", encoding="utf-8")
    git_repo.run("add", "src/app.py")

    changes = collect(cwd=git_repo.path)
    paths = {c.path for c in changes}
    assert "src/app.py" in paths

    change = next(c for c in changes if c.path == "src/app.py")
    assert change.added == [(1, "def handler():"), (2, "    return 1")]
    assert change.content is not None
    assert "def handler" in change.content


def test_collect_sees_nothing_when_nothing_is_staged(git_repo):
    assert collect(cwd=git_repo.path) == []


def test_collect_with_a_revision_range(git_repo):
    (git_repo / "b.py").write_text("VALUE = 2\n", encoding="utf-8")
    git_repo.run("add", "b.py")
    git_repo.run("commit", "-qm", "add b")

    changes = collect("HEAD~1...HEAD", cwd=git_repo.path)
    assert [c.path for c in changes] == ["b.py"]
    assert changes[0].added == [(1, "VALUE = 2")]


def test_collect_raises_on_a_bad_revision(git_repo):
    with pytest.raises(GitError):
        collect("no-such-ref...HEAD", cwd=git_repo.path)


def test_collect_files_treats_everything_as_added(tmp_path: Path):
    (tmp_path / "loose.py").write_text("A = 1\nB = 2\n", encoding="utf-8")
    changes = collect_files(["loose.py"], cwd=tmp_path)
    assert changes[0].added == [(1, "A = 1"), (2, "B = 2")]


def test_collect_files_skips_unreadable_paths(tmp_path: Path):
    assert collect_files(["missing.py"], cwd=tmp_path) == []


@pytest.mark.parametrize(
    "path, expected",
    [
        ("tests/test_orders.py", True),
        ("test_orders.py", True),
        ("src/orders_test.py", True),
        ("web/orders.spec.ts", True),
        ("src/orders.py", False),
        ("src/contest.py", False),
    ],
)
def test_is_test_path(path, expected):
    assert is_test_path(path) is expected


def test_file_change_language_helpers():
    assert FileChange("a/b.py").is_python()
    assert not FileChange("a/b.ts").is_python()
    assert FileChange("a/b.tsx").is_js_like()
    assert not FileChange("a/b.py").is_js_like()


def test_build_parser_defaults():
    args = build_parser().parse_args([])
    assert args.format == "text"
    assert args.strict is False
    assert args.rev is None


def test_build_parser_reads_flags():
    args = build_parser().parse_args(["--rev", "main...HEAD", "--strict", "--format", "json"])
    assert args.rev == "main...HEAD"
    assert args.strict is True
    assert args.format == "json"


def test_build_parser_rejects_unknown_format():
    with pytest.raises(SystemExit):
        build_parser().parse_args(["--format", "xml"])
