---
name: python-cli-subcommands
description: Use when adding or migrating Python CLI subcommands.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [python, cli, argparse, testing]
    related_skills: [codebase-inspection, merge-request-preparation]
---

# Python CLI subcommands

## When to Use

Use when a Python CLI needs explicit stages such as `lint` and `report`, or when old bare commands must remain compatible after introducing `lint`/`report`/similar subcommands.

## Procedure

1. Inspect the repo before editing: current branch, test tree, `pyproject.toml`, lint/test commands, and tests that call the parser directly.
2. Create a feature branch before editing.
3. Define the stage artifact first. A report stage usually needs a JSON artifact with a `schema_version`, source set, tool runs, statuses, errors, and findings. Do not rely on a manifest that stores only counts if the report stage must reconstruct per-tool runs.
4. Add subparsers in the CLI, but preserve backward compatibility by treating the primary stage as the default in `main()` when the first argument is not a known subcommand or global option.
5. Update tests that build the parser directly. The `main()` compatibility shim does not repair tests that call `build_parser().parse_args(...)`.
6. If merging several runs, choose the duplicate rule explicitly. Keep findings separate by source/tool unless the user asks to collapse different tools.
7. For SARIF or similar external formats, emit one run per tool/source when the user asks for per-run reporting; do not collapse tool statuses into one synthetic run.
8. Add fake-command tests for CLI plumbing when external tools are unavailable. Use a Python script that prints a version for `--version` and emits fixture output for the main invocation.
9. Run the project's normal verification: pytest, linter, and any integration markers. State clearly which tests skipped because external tools are absent.
10. If the package version changes, avoid two version sources: put the authoritative value in `src/<pkg>/__init__.py`, declare `dynamic = ["version"]` in `pyproject.toml`, and point setuptools at the module attribute. Add a short CHANGELOG entry describing behavior changes.
11. Commit atomically: artifact/format change, loader/merge, CLI wiring, docs.

## Pitfalls

- Put the old-CLI shim only in `main`, not in `build_parser`; direct parser tests still need explicit subcommands.
- A stage artifact must contain enough state for the later report stage: command, version, status, exit code, errors, notes, logs, and findings.
- Store paths with the run root. Relative paths are convenient for reports, but loaders need the root to reconstruct absolute paths across different runs.
- Do not deduplicate cross-tool findings by file/line alone if the tool is part of the identity; preserve tool attribution.
- Integration tests may silently skip. A passing pytest run is not enough to prove the CLI workflow; add fake external tool tests for the stage split.
- A CLI `--version` check proves the runtime module version, not the installed package metadata. Use `pip install --dry-run --no-build-isolation -e .` to verify dynamic setuptools version metadata.
- Keep the duplicate rule and SARIF run granularity in the CHANGELOG if they change behavior; those are user-visible API differences, not implementation details.

## Reference

See `references/argparse-subcommand-compat.md` for concrete argparse, loader, merge, and fake-tool snippets.
