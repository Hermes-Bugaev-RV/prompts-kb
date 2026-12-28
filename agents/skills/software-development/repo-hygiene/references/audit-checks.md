# Audit checks (copy-paste)

Snippets used for a read-only repo sweep. Run from the repo root.

## Tree and git state

```bash
find . -path ./.git -prune -o -type f -print | sort
git status --short
git log --oneline -20
git log --oneline origin/main..HEAD   # local commits not on the remote
git remote -v
```

## Broken relative markdown links

```bash
python3 - <<'PY'
import re, pathlib
bad = 0
for p in sorted(pathlib.Path('.').rglob('*.md')):
    if '.git' in p.parts:
        continue
    txt = p.read_text(encoding='utf-8', errors='replace')
    for m in re.finditer(r'\]\(([^)#]+?)\)', txt):
        target = m.group(1).strip()
        if target.startswith(('http', 'mailto:')):
            continue
        if not (p.parent / target).exists():
            print(f'{p}: broken -> {target}')
            bad += 1
print('broken links:', bad)
PY
```

## Feature check for a package's support files

```bash
cd <package-dir>
find references assets scripts -type f | sort
# every references/... assets/... scripts/... path named in SKILL.md must exist
grep -oE '(references|assets|scripts)/[A-Za-z0-9_./-]+' SKILL.md | sort -u \
  | while read -r p; do [ -e "$p" ] || echo "MISSING: $p"; done
for f in scripts/*.py; do python3 -m py_compile "$f" && echo "OK $f"; done
rm -rf scripts/__pycache__
```

## EOL audit

```bash
git ls-files --eol | grep -i crlf          # i/lf w/crlf => worktree only
grep -rlU $'\r' --exclude-dir=.git .      # raw worktree scan
python3 -c "
import pathlib
for p in pathlib.Path('.').rglob('*'):
    if p.is_file() and '.git' not in p.parts:
        b = p.read_bytes()
        if b'\r' in b:
            p.write_bytes(b.replace(b'\r\n', b'\n').replace(b'\r', b'\n'))
"
```

Stripping CR here changes no index entry when `.gitattributes` sets `eol=lf`, so no
commit is needed.

## Corruption scan in markdown

```bash
grep -rnE '^(<<<<<<<|=======|>>>>>>>)' --include='*.md' . --exclude-dir=.git
# duplicated sentence tails: read the intro/description paragraph of each package
# SKILL.md and look for a phrase that appears twice in one line
python3 - <<'PY'
import pathlib
for p in sorted(pathlib.Path('.').rglob('*.md')):
    if '.git' in p.parts:
        continue
    lines = p.read_text(encoding='utf-8', errors='replace').splitlines()
    for i in range(1, len(lines)):
        a, b = lines[i-1].strip(), lines[i].strip()
        if len(a) > 60 and a == b:
            print(f'{p}:{i+1}: {a[:120]}')
PY
```

## Counts and totals

```bash
grep -c '^### ' INDEX.md                    # entries; compare with declared total
find <category-dirs> -name '*.md' | wc -l   # prompts per category
find <package-dir> -type f | wc -l          # files in a package
```

## Post-change verification

```bash
git status --short
git log --oneline origin/main..HEAD
git ls-remote origin refs/heads/<branch> refs/heads/main
grep -rlU $'\r' --exclude-dir=.git . || echo 'no CR in worktree'
```
