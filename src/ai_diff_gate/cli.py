"""Command line entry point."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .config import load as load_config
from .diff import GitError, collect, collect_files, repo_root
from .engine import exit_code, run
from .report import FORMATTERS, as_text

EPILOG = """\
範例：
  ai-diff-gate                          檢查已 staged 的變更（pre-commit 用這個）
  ai-diff-gate --rev origin/main...HEAD 檢查一個分支的所有變更（CI 用這個）
  ai-diff-gate --files src/api.py       整個檔案當成新增來檢查
  ai-diff-gate --format github          輸出 GitHub Actions 註記
  ai-diff-gate --strict                 warn 也算失敗

離開碼：0 沒有阻擋項，1 有 error（--strict 時 warn 也算），2 執行環境有問題。
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-diff-gate",
        description="在 commit 之前擋下 AI 產出的程式碼常見的地雷。",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--rev", metavar="REV", help="檢查某個 revision range，例如 origin/main...HEAD")
    parser.add_argument("--files", nargs="+", metavar="PATH", help="直接檢查指定檔案的全部內容")
    parser.add_argument("--format", choices=sorted(FORMATTERS), default="text", help="輸出格式")
    parser.add_argument("--strict", action="store_true", help="warn 也讓離開碼變成 1")
    parser.add_argument("--no-color", action="store_true", help="不要輸出顏色")
    parser.add_argument("--version", action="version", version=f"ai-diff-gate {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        root = repo_root() if not args.files else Path.cwd()
    except GitError:
        print("ai-diff-gate: 這裡不是 git repository", file=sys.stderr)
        return 2

    try:
        config = load_config(root)
    except ValueError as exc:
        print(f"ai-diff-gate: {exc}", file=sys.stderr)
        return 2

    try:
        if args.files:
            changes = collect_files(args.files, cwd=root)
        else:
            changes = collect(args.rev, cwd=root)
    except GitError as exc:
        print(f"ai-diff-gate: {exc}", file=sys.stderr)
        return 2

    findings = run(changes, config)

    formatter = FORMATTERS[args.format]
    if formatter is as_text:
        colour = sys.stdout.isatty() and not args.no_color
        output = as_text(findings, colour=colour)
    else:
        output = formatter(findings)
    if output:
        print(output)

    return exit_code(findings, strict=args.strict)


if __name__ == "__main__":
    raise SystemExit(main())
