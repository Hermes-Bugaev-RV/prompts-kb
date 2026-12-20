#!/usr/bin/env python3
"""Comment budget check for HDL/UVM bench sources.

Usage:
    python3 comment_ratio.py [--max-ratio 20] [--max-header 6] PATH [PATH ...]

A PATH may be a file or a directory (walked for *.sv / *.svh). The script reports, per
file, the comment share of all lines and the length of the first comment block (treated
as the file header: leading code lines such as the `timescale and `ifndef directives are
skipped). Exit code 1 when any file exceeds the comment budget or the header budget.

Output is ASCII-only, so the check behaves on a Windows console too.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

SUFFIXES = (".sv", ".svh")


def comment_flags(lines: list[str]) -> list[bool]:
    """Marks comment lines, folding /* ... */ blocks into the same flags."""
    flags: list[bool] = []
    in_block = False
    for raw in lines:
        text = raw.strip()
        if in_block:
            flags.append(True)
            if "*/" in text:
                in_block = False
            continue
        if text.startswith("/*"):
            flags.append(True)
            in_block = "*/" not in text
            continue
        flags.append(text.startswith("//"))
    return flags


def header_length(flags: list[bool]) -> int:
    """Length of the first comment block; leading non-comment lines are skipped."""
    index = 0
    total = len(flags)
    while index < total and not flags[index]:
        index += 1
    length = 0
    while index < total and flags[index]:
        index += 1
        length += 1
    return length


def iter_files(paths: list[str]):
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            for candidate in sorted(path.rglob("*")):
                if candidate.suffix in SUFFIXES:
                    yield candidate
        elif path.is_file():
            yield path


def main() -> int:
    parser = argparse.ArgumentParser(description="Check HDL/UVM comment budgets")
    parser.add_argument("--max-ratio", type=int, default=20, help="max comment share, percent")
    parser.add_argument("--max-header", type=int, default=6, help="max file header lines")
    parser.add_argument("paths", nargs="+")
    args = parser.parse_args()

    failures = 0
    checked = 0
    for path in iter_files(args.paths):
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        if not lines:
            continue
        checked += 1
        flags = comment_flags(lines)
        comments = sum(1 for flag in flags if flag)
        ratio = (100 * comments) // len(lines)
        header = header_length(flags)
        bad = []
        if ratio > args.max_ratio:
            bad.append(f"ratio {ratio}% > {args.max_ratio}%")
        if header > args.max_header:
            bad.append(f"header {header} > {args.max_header} lines")
        status = "FAIL" if bad else "ok"
        detail = "; ".join(bad) if bad else f"{ratio}% comments, header {header}"
        print(f"{status:4s} {path}  ({len(lines)} lines, {detail})")
        failures += 1 if bad else 0

    print(f"--- {checked} file(s) checked, {failures} over budget")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
