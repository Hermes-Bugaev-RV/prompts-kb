# Argparse subcommand compatibility

Use these patterns when a Python CLI moves from a single command to subcommands while preserving old usage.

## Default subcommand shim

```python
def main(argv: list[str] | None = None) -> int:
    argv = list(argv if argv is not None else sys.argv[1:])

    if not argv:
        build_parser().print_help()
        return 0

    if argv[0] not in {"lint", "report", "--help", "-h", "--version"}:
        argv = ["lint"] + argv

    args = build_parser().parse_args(argv)
    return args_handler(args)
```

## Parser helpers in tests

If tests call `build_parser().parse_args(...)` directly, they must pass the subcommand explicitly:

```python
def _settings(*argv: str):
    parser = build_parser()
    return build_settings(parser.parse_args(["lint", *argv]), resolve_tools=False)
```

Do not assume the `main()` shim repairs direct parser tests.

## Stage artifact for report

A mergeable stage artifact should include at least:

```json
{
  "schema_version": 1,
  "run": {
    "name": "example",
    "root": "C:/repo",
    "started_at": "2026-01-01T10:00:00",
    "finished_at": "2026-01-01T10:01:00"
  },
  "source_set": {
    "files": ["rtl/top.sv"],
    "incdirs": ["rtl/include"]
  },
  "tool_runs": [
    {
      "name": "Verible",
      "status": "findings",
      "findings": [
        {
          "tool": "Verible",
          "file": "rtl/top.sv",
          "line": 12,
          "rule": "module-filename",
          "message": "module name does not match file name"
        }
      ]
    }
  ]
}
```

The loader should store or reconstruct the run root so relative paths remain unambiguous across multiple runs.

## Fake external tool for CLI tests

When the real external tool is not installed, generate a command that behaves like it:

```python
import sys

if "--version" in sys.argv[1:]:
    print("fake-tool 1.0")
    raise SystemExit(0)

sys.stdout.write("fixture output\n")
raise SystemExit(1)
```

Wrap it as a command string for the CLI:

```python
command = f'"{sys.executable}" "{script_path}"'
```

This validates stage plumbing without requiring `verible`, `verilator`, or other external binaries.

## Single source of truth for package version

When a CLI package needs both a setuptools metadata version and a runtime `__version__`, prefer dynamic version metadata instead of hard-coding the version in `pyproject.toml`:

```toml
[project]
name = "sv-static-analysis"
dynamic = ["version"]

[tool.setuptools.dynamic]
version = { attr = "svsa.__version__" }
```

Then bump only the package module attribute:

```python
# src/svsa/__init__.py
__version__ = "0.2.0"
```

Verify package metadata without installing:

```bash
python -m pip install --dry-run --no-build-isolation -e .
```

Expected output contains `Would install sv-static-analysis-0.2.0`. If pip reports that the build backend is unavailable, ensure `setuptools` is installed in the Python environment used for the metadata check. Running the CLI from source still needs the module attribute, because `importlib.metadata` may not know the package until it is installed.
