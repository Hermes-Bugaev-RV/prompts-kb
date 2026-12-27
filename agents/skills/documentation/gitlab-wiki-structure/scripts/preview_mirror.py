#!/usr/bin/env python3
# Локальное зеркало wiki для предпросмотра в VS Code: канон страниц не меняется.
# Почему: VS Code резолвит только реальные пути, wiki-ссылки GitLab без .md в нём битые.
import argparse
import pathlib
import re
import shutil
import sys
from urllib.parse import unquote

# Без внешней захватывающей группы: иначе group(1) = вся ссылка, label и href меняются местами.
MD_LINK = re.compile(r"!?\[([^\]]*)\]\(([^)]*)\)")
KNOWN_EXT = (".md", ".markdown", "svg", "png", "jpg", "jpeg", "gif", "pdf", "drawio")
SKIP_DIRS = {"_preview", "_no-commit", ".git", ".vscode"}


def rewrite_text(text: str, stats: dict | None = None) -> str:
    """Добавляет .md к wiki-ссылкам; ассеты, внешние URL и якоря остаются как есть."""

    def repl(m: re.Match) -> str:
        label, href = m.group(1), m.group(2)
        if href.startswith(("http://", "https://", "mailto:")):
            return m.group(0)

        # GitLab-редактор сохраняет percent-encoding кириллицы: локально путь
        # должен совпадать с реальным именем файла и быть читаемым.
        path, fragment = (href.split("#") + [""])[:2]
        path = unquote(path)
        if path and not path.rsplit(".", 1)[-1].lower() in KNOWN_EXT:
            path += ".md"
        # CommonMark не допускает незаэкранированный пробел в destination.
        path = path.replace(" ", "%20")

        target = path + (f"#{fragment}" if fragment else "")
        if stats is not None and target != href:
            stats["rewritten"] += 1
        return f"[{label}]({target})"

    return MD_LINK.sub(repl, text)


def unresolved_links(text: str, base: pathlib.Path) -> list[str]:
    """Относительные ссылки, у которых нет файла относительно dirname страницы."""
    bad = []
    for m in MD_LINK.finditer(text):
        href = m.group(2)
        if href.startswith(("http://", "https://", "mailto:")):
            continue
        path = unquote(href.split("#")[0])
        if path and not (base / path).exists():
            bad.append(href)
    return bad


def build_mirror(root: pathlib.Path, out: pathlib.Path) -> tuple[int, int, list[str]]:
    pages, rewritten, broken = 0, 0, []
    mirror: dict[pathlib.Path, pathlib.Path] = {}

    # Ассеты копируются до проверки: относительные ссылки на картинки ведут
    # в зеркало, а не в исходный репозиторий.
    assets = root / "assets"
    if assets.is_dir():
        target = out / "assets"
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(assets, target)

    for src in sorted(root.rglob("*.md")):
        rel = src.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        stats = {"rewritten": 0}
        dst = out / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(rewrite_text(src.read_text(encoding="utf-8"), stats), encoding="utf-8")
        pages += 1
        rewritten += stats["rewritten"]
        mirror[dst] = rel

    # Проверка вторым проходом: цель ссылки могла ещё не быть записана в первом.
    for dst, rel in mirror.items():
        for bad in unresolved_links(dst.read_text(encoding="utf-8"), dst.parent):
            broken.append(f"{rel} -> {bad}")
    return pages, rewritten, broken


def main() -> int:
    ap = argparse.ArgumentParser(description="Зеркало wiki для предпросмотра в VS Code")
    ap.add_argument("--root", help="корень wiki-репозитория (default: родитель scripts/)")
    ap.add_argument("--out", help="куда писать зеркало (default: <root>/_preview)")
    ap.add_argument("--check", action="store_true", help="только проверить ссылки, ничего не писать")
    args = ap.parse_args()

    # Корень — от расположения скрипта, не от cwd: зеркало собирают из любой папки.
    root = pathlib.Path(args.root).resolve() if args.root else pathlib.Path(__file__).resolve().parent.parent
    out = pathlib.Path(args.out).resolve() if args.out else root / "_preview"

    if args.check:
        broken = []
        for src in sorted(root.rglob("*.md")):
            rel = src.relative_to(root)
            if any(part in SKIP_DIRS for part in rel.parts):
                continue
            for bad in unresolved_links(rewrite_text(src.read_text(encoding="utf-8")), root / rel.parent):
                broken.append(f"{rel} -> {bad}")
        print(f"неразрешимых ссылок: {len(broken)}")
        for line in broken:
            print("  ", line)
        return 1 if broken else 0

    pages, rewritten, broken = build_mirror(root, out)
    print(f"страниц: {pages}, ссылок переписано: {rewritten}, зеркало: {out}/")
    for line in broken:
        print("  ", line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
