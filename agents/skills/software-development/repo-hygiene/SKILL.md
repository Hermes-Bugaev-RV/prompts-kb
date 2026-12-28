---
name: repo-hygiene
description: "Use when tidying a repo: audit drift, clean history."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [git, repo, hygiene, audit, docs, history, conventional-commits, eol, markdown]
    category: software-development
    related_skills: [github, llm-wiki]
---

# Repository Hygiene

Tidy an existing repo without guessing: audit first, fix documents to match the
real tree, rewrite messy local history into atomic commits on a branch, deliver as
a PR. Applies to docs/knowledge-base repos (README + INDEX/CONTRIBUTING + nested
packages) as much as to code repos.

## When to use

- "наведи порядок в проекте", "clean up the repo", pre-PR housekeeping.
- Files were moved/renamed/updated and the docs still point at old paths.
- `main` is ahead of `origin/main` with junk messages (`refactor: 1`, `wip`, `fix`).
- Worktree shows CRLF while `.gitattributes` says `eol=lf`.
- A package/index entry claims a version or file set that the package no longer has.

## Procedure

### 1. Audit read-only first (do not edit while auditing)

Run every check in one or two batched calls; see `references/audit-checks.md` for
the exact snippets. Minimum set:

- `git status --short`, `git branch -a`, `git log --oneline -20`, `git log origin/main..HEAD`
  (unpushed local commits), `git remote -v`.
- Real file tree (`find . -path ./.git -prune -o -type f -print | sort`) vs the tree
  drawn in `README.md`; note every directory the docs do not mention and vice versa.
- Broken relative markdown links across all `.md` (script, not eyeballing).
- Every count the docs state (entries, files per package) — recompute programmatically.
- Index entries vs reality: does the entry's version match the package's frontmatter
  (`version:` in `SKILL.md`)? Is its composition/file list complete? Are there files in
  the tree with no index entry (new files), or entries for files that were deleted?
- `git ls-files --eol | grep -i crlf` — worktree EOL vs index.
- Package integrity: every `references/*.md`, `assets/*`, `scripts/*` path mentioned in
  the package's SKILL.md exists; `python3 -m py_compile` passes for every script.
- Merge-artifact corruption: duplicated sentence tails, conflict markers
  (`^(<<<<<<<|=======|>>>>>>>)`), consecutive duplicate lines in `.md`.

### 2. Propose, then confirm

Present findings as **facts**, then a numbered list of proposals sorted by impact
(see the always-on protocol in the agent's SOUL.md). Do the mechanical, reversible
fixes; ask via `clarify` only about decisions that are destructive or where intent
is genuinely unknown — typically two questions, recommended option first:

- rewrite history vs push as-is vs stay local;
- a file that was deleted in git but is still indexed: drop the entry, or restore
  the file from history.

Never guess on those two; they are cheap to ask and expensive to redo.

### 3. Sync docs to the tree

- README: redraw the structure block to the real directories; recompute the counts.
- INDEX/catalogue: fix link targets, update version + composition from the package
  itself, add entries for unindexed files, DELETE entries whose files are gone, and
  keep the declared total equal to the real number of entries.
- Path conventions that moved (e.g. `skills/<name>/` -> `agents/skills/<name>/`) must be
  fixed in every doc that names them — README, INDEX links, CONTRIBUTING instructions.
- Verify: link check prints zero broken links; counts match a fresh `grep -c`.

### 4. Rewrite messy local history into a branch

Use `--mixed` (never `--hard` — it would throw away the worktree that holds the real state):

```bash
git reset --mixed origin/main     # main -> origin/main, worktree untouched, index reset
git switch -c refactor_ai/<topic> # branch from the clean base
```

Then stage by logical unit and commit each separately. `git add -A <oldpath> <newpath>`
stages the move and the deletions together so git records a rename (`R100`) without
`git mv`; this is the right move when the files were already relocated in the worktree.
Commit order: moves/renames, new content, doc sync. Each commit message follows the
user's Conventional Commits variant:

```
type(scope): subject in Russian present tense, lowercase start, no trailing period

Body: what changed and why, one blank line after the header.
```

Old commits remain reachable through the reflog — say so in the report.

### 5. Normalize EOL without inventing a commit

With `text`/`eol=lf` attributes the index is already LF (`i/lf w/crlf`), so stripping CR
from worktree files produces **no git diff** — it is a worktree action, not a commit.
Re-materialize with `git checkout -- <paths>` or replace `\r\n` -> `\n` in bytes, then
confirm `grep -rlU $'\r' --exclude-dir=.git .` is empty.

### 6. Deliver and verify

- Push the branch (`git push -u origin <branch>`); the push output prints the
  `pull/new/<branch>` URL to hand to the user when `gh` is unavailable.
- Never merge without an explicit request; report the PR link instead.
- Verify before reporting: `git status` clean, `main` == `origin/main`, no CRLF, link
  check zero, `py_compile` OK, remote refs confirmed with `git ls-remote origin
  refs/heads/<branch> refs/heads/main`.
- Clean up anything your own checks created (`scripts/__pycache__` from `py_compile`).

## Pitfalls

- **Do not "fix" trailing double spaces in `.md` files.** Two trailing spaces are a
  markdown hard line break; mass whitespace cleanup breaks the rendered output.
- **EOL normalization is not a commit** — the index already stores LF under
  `eol=lf`; a commit attempt yields an empty diff and confuses the history.
- **A version in the catalogue drifts silently from the package.** Always compare the
  index's claimed version with the `version:` field of the package's own SKILL.md and
  refresh the composition list from the actual file tree, not by memory.
- **Ask before rewriting `main`.** A dirty local `main` holding junk `refactor: 1`
  commits is a decision point; `--mixed` reset + new branch is the recommended option,
  but only after the user confirms.
- **Deleted-but-indexed files**: a file deleted in an earlier commit while the index
  still describes it is a broken link waiting to be clicked. Remove the entry or
  restore the file — do not leave the mismatch.
- **Read-only audit before edits**: never start editing on the first directory listing;
  the audit is what makes the proposals accurate, and the user expects findings before
  patches.

## Verification checklist

- [ ] Broken relative links in `.md`: 0
- [ ] Index entry count == declared total; every indexed path exists
- [ ] Every file in the tree has a doc mention (or an explicit "not indexed" reason)
- [ ] `git ls-files --eol` shows no `w/crlf` where `eol=lf` is configured
- [ ] Package scripts pass `py_compile`, referenced support files exist
- [ ] Commits: one logical change each, `type(scope): ...` conformant
- [ ] `main` == `origin/main`; branch pushed; PR URL reported
