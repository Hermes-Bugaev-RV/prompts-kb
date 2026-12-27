---
name: merge-request-preparation
description: "Use when merging a finished branch into develop."
version: 0.1.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [git, merge-request, review, workflow]
    related_skills: [github, building-uvm-block-env]
    requires_toolsets: [terminal, file]
---

# Preparing a Branch for Merge into the Integration Branch

**When to use:** a working branch is finished and must be reviewed and merged into `develop`/`main`, or the user asks for the merge/MR message; also when the branch has drifted behind the target and a clean merge is not obvious.

The deliverable is a merge/MR message the reviewer can act on, plus an explicit list of what must be reconciled before the merge. Do the analysis, hand over the commands, **do not push and do not merge** unless asked.

## Procedure

1. **Establish the branch relationship.**
   ```bash
   git log --oneline <target>..HEAD        # what the branch brings
   git log --oneline HEAD..<target>        # how far behind the target moved
   git merge-base <target> HEAD
   git diff --stat <target>...HEAD         # size of the change
   ```
   Report the commit count and the +/- line count in the message; they set the reviewer's expectation.

2. **Dry-run the merge without touching the worktree** (git >= 2.36):
   ```bash
   git merge-tree --write-tree <target> HEAD
   ```
   It prints the merged tree OID and a conflict section, and never writes to the working tree — safe inside a `git worktree` where other sessions are working. A clean result means *no textual conflicts*, nothing more.

3. **Audit side artifacts that exist only on the target.** A branch that renames identifiers (interface instances, top module, SVA modules, file names) breaks files added on the integration branch after the branch was cut:
   ```bash
   git diff --name-only <merge-base> <target>
   git show <target>:<path> | grep -n '<old name>'
   ```
   Signal-list/dumpspec files, `wave.do`, runner file lists and docs are the usual ones. These merge cleanly and fail only at run time, so they belong in the message as a required pre-merge fix, with the corrected content spelled out.

4. **Run the gate at HEAD.** Full regression on the current HEAD (never a run that predates the last commit), plus coverage if percentages are quoted. Include seeds and durations — a reviewer must be able to reproduce the claim.

5. **Write the message** in the repo's commit convention (see `templates/merge-message.md`): `type(scope): subject` with lowercase Latin `type(scope)`, Russian present-tense subject starting lowercase and without a period, exactly one blank line, then the body. For a squash merge the header follows that convention; for a plain merge the header is `Merge branch '<branch>' into <target>` and the summary goes in the MR description.

6. **Hand over the commands** the user will run: merge the target into the branch, apply the flagged fix, re-run regression, push, open the MR.

## Pitfalls

- **A conflict-free dry-run is not a safe merge.** Two branches can edit the same config file in non-overlapping hunks and still produce a combination that does not work. Semantic reconciliation (names, signal lists, expected counters) is a separate check from textual conflicts.
- **Recommend a merge, not a squash, when the branch carries checkpoint commits.** Squashing destroys a per-stage history that exists precisely for bisecting which change broke which test. State the recommendation in the message instead of silently picking one.
- **Submodules merge as gitlinks.** A doc/RTL change inside a submodule must be committed in the submodule first, then the gitlink updated in the parent; check `git diff <target>...HEAD` for pointer changes and say which pointer moves.
- **Never quote results older than HEAD.** Regressions, coverage percentages and assertion counts must all come from runs made after the last commit on the branch; a run from the base branch proves nothing about the merge.
- **Name the deferred work explicitly.** Uncovered bins, parameters never exercised, and known limitations belong in the message under a separate heading — silence reads as "done" and the reviewer inherits the surprise.
