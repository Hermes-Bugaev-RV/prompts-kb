#!/usr/bin/env python3
"""Проверяет wiki-репозиторий: (page) -> page.md, (page#anchor) -> заголовок,
и структуру markdown-таблиц.

GitLab wiki — отдельный репозиторий; ссылки на страницы пишутся без .md.
Скрипт обходит *.md, включая _sidebar.md. Вывод — ASCII (Windows console).
"""
import argparse
import re
from pathlib import Path

LINK = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
SKIP_PREFIXES = ("http://", "https://", "mailto:", "tel:", "/")
HEADING = re.compile(r"^#{1,6}\s+(.+?)\s*$")
DELIM = re.compile(r"^\s*\|\s*:?-{2,}:?\s*(?:\|\s*:?-{2,}:?\s*)*\|\s*$")


def slugify(text):
    """Anchor as GitLab builds it: lowercase, markup and punctuation removed,
    whitespace runs collapsed to single hyphens."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)  # links -> their text
    text = re.sub(r"[`*_]", "", text).strip().lower()
    text = re.sub(r"\s+", "-", text)
    slug = "".join(c for c in text if c.isalnum() or c == "-")
    return re.sub(r"-+", "-", slug).strip("-")


def anchors_of(text):
    return {slugify(m.group(1)) for m in HEADING.finditer(text)}


def page_of(source, target):
    """Wiki page link has no extension; a file link keeps it."""
    name = target.split("#", 1)[0]
    if not name:
        return None
    path = Path(name)
    if not path.suffix:
        path = path.with_suffix(".md")
    return (source.parent / path).resolve()


def check_tables(source, text, problems):
    lines = text.splitlines()
    in_code = False
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.strip().startswith("```"):
            in_code = not in_code
            i += 1
            continue
        if not in_code and line.strip().startswith("|"):
            j = i
            while j < len(lines) and lines[j].strip().startswith("|"):
                j += 1
            block = lines[i:j]
            if len(block) >= 2 and not DELIM.match(block[1]):
                problems.append(
                    f"table starting line {i + 1}: second row is not a delimiter row")
            cols = block[0].count("|")
            for k, row in enumerate(block):
                if row.count("|") != cols:
                    problems.append(
                        f"table starting line {i + 1}: row {i + 1 + k} has "
                        f"{row.count('|')} pipes, header has {cols}")
            i = j
        else:
            i += 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root", nargs="?", default=".")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    files = sorted(p for p in root.rglob("*.md") if ".git" not in p.parts)
    if not files:
        print(f"no markdown files under {root}")
        return 1

    text = {p: p.read_text(encoding="utf-8") for p in files}
    anchor = {p: anchors_of(text[p]) for p in files}
    broken_links = 0
    broken_anchors = 0
    table_problems = 0

    for source in files:
        shown = source.relative_to(root)
        for match in LINK.finditer(text[source]):
            target = match.group(1)
            if target.startswith(SKIP_PREFIXES):
                continue
            if target.startswith("#"):
                name = target.lstrip("#")
                if name and name not in anchor[source]:
                    print(f"{shown}: anchor {target} has no matching heading")
                    broken_anchors += 1
                continue
            name = target.split("#", 1)[1] if "#" in target else ""
            page = page_of(source, target)
            if page is None:
                continue
            if not page.exists():
                try:
                    shown_target = page.relative_to(root)
                except ValueError:
                    shown_target = page
                print(f"{shown}: broken link {target!r} -> {shown_target}")
                broken_links += 1
            elif name and page in anchor and name not in anchor[page]:
                print(f"{shown}: anchor {name!r} not in {page.name} "
                      f"(available: {', '.join(sorted(anchor[page]))})")
                broken_anchors += 1
        problems = []
        check_tables(source, text[source], problems)
        for problem in problems:
            print(f"{shown}: {problem}")
        table_problems += len(problems)

    if broken_links or broken_anchors or table_problems:
        print(f"broken links: {broken_links}, broken anchors: {broken_anchors}, "
            f"table problems: {table_problems}")
        return 1
    print(f"OK: {len(files)} files, links, anchors and tables consistent")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
