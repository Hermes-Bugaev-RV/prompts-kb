#!/usr/bin/env python3
# Проверяет, что относительные ссылки в wiki разрешаются в существующие страницы/ассеты.
import glob, os, re, urllib.parse, sys

root = sys.argv[1] if len(sys.argv) > 1 else '.'
rel = lambda p: os.path.relpath(p, root)
pages = {rel(p)[:-3] for p in glob.glob(f'{root}/**/*.md', recursive=True)}
assets = {rel(p) for p in glob.glob(f'{root}/assets/**/*', recursive=True) if os.path.isfile(p)}
bad = []
for page in sorted(pages):
    text = open(os.path.join(root, page + '.md'), encoding='utf-8').read()
    for m in re.finditer(r'!?\[([^\]]*)\]\(([^)]+)\)', text):
        target = urllib.parse.unquote(m.group(2))
        if target.startswith(('http', '#')):
            continue
        cand = os.path.normpath(os.path.join(os.path.dirname(page), target.split('#')[0]))
        if cand in pages or cand in assets or cand + '.md' in pages:
            continue
        bad.append((page, m.group(2)))
print(f'pages: {len(pages)} | broken links: {len(bad)}')
for b in bad:
    print(' ', b)