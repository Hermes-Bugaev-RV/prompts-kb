#!/usr/bin/env python3
"""Check relative links, anchors, orphan docs and stale names in a markdown tree.

Usage:
    python check_docs.py [ROOT] [--index PATH] [--stale OLD[=NEW]] [--quiet]

ROOT defaults to the current directory; --index defaults to docs/README.md,
falling back to README.md. Exit code is 1 when a hard problem is found.

ASCII output only (Windows console safe).
"""

from __future__ import annotations

import argparse
import re
import sys
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote

SKIP_DIRS = {".git", "node_modules", "vendor", "dist", "build", ".venv", "venv", "__pycache__"}
FENCE = re.compile(r"^\s*(```|~~~)")
LINK = re.compile(r"!?\[[^\]]*\]\(\s*<?([^)>\s]+)>?(?:\s+\"[^\"]*\")?\s*\)")
INLINE_CODE = re.compile(r"`[^`]*`")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
EXPLICIT_ANCHOR = re.compile(r"<a\s+(?:name|id)=\"([^\"]+)\"", re.I)
HTML_TAG = re.compile(r"<[^>]+>")


@lru_cache(maxsize=None)
def read(path: Path) -> str:
    """Read once: a doc is a link target many times, re-parsing it is quadratic."""
    return path.read_text(encoding="utf-8", errors="replace")


def strip_code(text: str) -> str:
    """Blank out fenced blocks and inline code so their brackets are not links."""
    out, in_fence = [], False
    for line in text.splitlines():
        if FENCE.match(line):
            in_fence = not in_fence
            out.append("")
            continue
        out.append("" if in_fence else INLINE_CODE.sub("", line))
    return "\n".join(out)


def slug(text: str) -> str:
    text = HTML_TAG.sub("", text)
    text = text.replace("`", "")
    out = []
    for ch in text.strip().lower():
        if ch.isalnum() or ch in "-_":
            out.append(ch)
        elif ch in " \t":
            out.append("-")
    return "".join(out)


@lru_cache(maxsize=None)
def anchors(path: Path) -> frozenset[str]:
    text = read(path)
    seen: dict[str, int] = {}
    found: set[str] = set()
    in_fence = False
    for line in text.splitlines():
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for name in EXPLICIT_ANCHOR.findall(line):
            found.add(name.lower())
        m = HEADING.match(line)
        if m:
            base = slug(m.group(2))
            n = seen.get(base, 0)
            seen[base] = n + 1
            found.add(base if n == 0 else f"{base}-{n}")
    return frozenset(found)


@lru_cache(maxsize=None)
def links(path: Path) -> tuple[str, ...]:
    return tuple(LINK.findall(strip_code(read(path))))


def md_files(root: Path) -> list[Path]:
    result = []
    for path in root.rglob("*.md"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        result.append(path)
    return sorted(result)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--index", default=None)
    ap.add_argument("--stale", action="append", default=[], metavar="OLD[=NEW]")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    files = md_files(root)
    if not files:
        print(f"No markdown under {root}")
        return 0

    index = (root / args.index).resolve() if args.index else root / "docs" / "README.md"
    if args.index is None and not index.exists():
        index = root / "README.md"
    index_label = index.relative_to(root).as_posix() if index.is_relative_to(root) else str(index)

    problems: list[str] = []
    warnings: list[str] = []

    # --- links and anchors -------------------------------------------------
    for path in files:
        rel = path.relative_to(root).as_posix()
        for spec in links(path):
            if "://" in spec or spec.startswith("mailto:") or spec.startswith("#!"):
                continue
            target, _, frag = spec.partition("#")
            target = unquote(target)
            frag = unquote(frag)
            dest = path if not target else (path.parent / target).resolve()
            if not dest.exists():
                problems.append(f"{rel}: link -> {spec} (missing target)")
                continue
            if frag and dest.suffix.lower() == ".md":
                if frag.lower() not in anchors(dest):
                    problems.append(f"{rel}: link -> {spec} (missing anchor)")

    # --- orphan docs -------------------------------------------------------
    if index.exists():
        reachable: set[Path] = set()
        queue = [index.resolve()]
        readme = (root / "README.md").resolve()
        if readme.exists() and readme != index.resolve():
            queue.append(readme)  # README is an entry point even when the index is elsewhere
        while queue:
            cur = queue.pop()
            if cur in reachable or cur.suffix.lower() != ".md" or not cur.exists():
                continue
            reachable.add(cur)
            for spec in links(cur):
                target = unquote(spec.partition("#")[0])
                if not target or "://" in target or target.startswith("mailto:"):
                    continue
                dest = (cur.parent / target).resolve()
                if dest.is_dir():
                    queue.extend(dest.rglob("*.md"))  # a directory link reaches its whole tree
                elif dest.suffix.lower() == ".md" and dest not in reachable:
                    queue.append(dest)
        for path in files:
            if path.resolve() not in reachable:
                warnings.append(f"{path.relative_to(root).as_posix()} (not reachable from {index_label})")

    # --- duplicate headings ------------------------------------------------
    for path in files:
        rel = path.relative_to(root).as_posix()
        text = read(path)
        counts: dict[str, int] = {}
        in_fence = False
        for line in text.splitlines():
            if FENCE.match(line):
                in_fence = not in_fence
                continue
            m = None if in_fence else HEADING.match(line)
            if m:
                base = slug(m.group(2))
                counts[base] = counts.get(base, 0) + 1
        for base, n in counts.items():
            if n > 1:
                warnings.append(f"{rel}: heading '{base}' x{n}; later copies are #{base}-1, #{base}-2")

    # --- stale names -------------------------------------------------------
    for spec in args.stale:
        old, _, new = spec.partition("=")
        pattern = re.compile(r"\b" + re.escape(old) + r"\b")
        hits = 0
        for path in files:
            for num, line in enumerate(read(path).splitlines(), 1):
                if pattern.search(line):
                    hits += 1
                    if not args.quiet:
                        suffix = f" (now '{new}')" if new else ""
                        problems.append(f"{path.relative_to(root).as_posix()}:{num}: '{old}'{suffix}")
        if not hits:
            print(f"stale '{old}': clean")

    # --- report ------------------------------------------------------------
    print(f"files: {len(files)}  hard: {len(problems)}  warn: {len(warnings)}")
    for label, items in (("PROBLEM", problems), ("WARN", warnings)):
        for item in items:
            print(f"{label}: {item}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
