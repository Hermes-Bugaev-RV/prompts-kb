#!/usr/bin/env python3
"""Prove that a refactor changed comments only.

Usage:
    python3 code_equal.py SNAPSHOT_ROOT REPO_ROOT REL_PATH [REL_PATH ...]

REL_PATH is a file or directory present under both roots (e.g.
tests/block/utils/tick_generator). Each current .sv/.svh file is compared with its
snapshot twin after comments are stripped string-aware: // line comments, /* */
blocks and blank-line/whitespace churn are ignored, so a comment rewrite keeps the
file equal while any changed code line reports DIFF.
"""
from __future__ import annotations

import sys
from pathlib import Path

SUFFIXES = (".sv", ".svh")


def strip_comments(text: str) -> str:
    """Убирает комментарии, не трогая строковые литералы."""
    out: list[str] = []
    i, n = 0, len(text)
    in_line = in_block = in_str = False
    while i < n:
        c = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if in_line:
            if c == "\n":
                in_line = False
                out.append(c)
            i += 1
            continue
        if in_block:
            if c == "*" and nxt == "/":
                in_block = False
                i += 2
            else:
                i += 1
            continue
        if in_str:
            out.append(c)
            if c == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if c == '"':
                in_str = False
            i += 1
            continue
        if c == '"':
            in_str = True
            out.append(c)
            i += 1
            continue
        if c == "/" and nxt == "/":
            in_line = True
            i += 2
            continue
        if c == "/" and nxt == "*":
            in_block = True
            i += 2
            continue
        out.append(c)
        i += 1
    # Пустые строки не несут кода: удаление комментария не должно давать DIFF
    lines = [line.rstrip() for line in "".join(out).splitlines() if line.strip()]
    return "\n".join(lines)


def files_under(root: Path, rel: Path) -> dict[Path, Path]:
    path = root / rel
    if path.is_file():
        return {rel: path}
    return {f.relative_to(root): f for f in path.rglob("*") if f.suffix in SUFFIXES}


def main() -> int:
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    snap = Path(sys.argv[1])
    repo = Path(sys.argv[2])
    bad = 0
    for raw in sys.argv[3:]:
        rel = Path(raw)
        old_files = files_under(snap, rel)
        new_files = files_under(repo, rel)
        for gone in sorted(set(old_files) - set(new_files)):
            print(f"GONE {gone}")
            bad += 1
        for new in sorted(set(new_files) - set(old_files)):
            print(f"NEW  {new}")
            bad += 1
        for key in sorted(set(old_files) & set(new_files)):
            a = strip_comments(old_files[key].read_text(encoding="utf-8", errors="replace"))
            b = strip_comments(new_files[key].read_text(encoding="utf-8", errors="replace"))
            if a != b:
                print(f"DIFF {key}")
                bad += 1
    print(f"--- {'OK' if bad == 0 else str(bad) + ' mismatch(es)'}")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
