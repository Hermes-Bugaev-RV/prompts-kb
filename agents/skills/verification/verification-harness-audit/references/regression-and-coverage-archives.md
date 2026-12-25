# Regression and Coverage Archive Design

Use this when adding or auditing archives for `doit regress`, `doit coverage`, or related reporting tasks.

## Minimum archive shape

```text
build/_regress/<timestamp>/
  summary.txt
  summary.json
  run.log

build/_coverage/<timestamp>/
  summary.txt
  summary.json
  coverage.log
  reports/
    <block>[_<cfg>]_merged.rpt
    <block>_all_cfg.rpt
```

Do not force the same archive for both tasks unless coverage is run automatically inside `regress`. Separate timestamps preserve reproducibility and make it clear what operation produced the artifact.

## Full-log capture checklist

1. **Create the archive directory before the first child stage.** If the directory is created only after all runs finish, there is no way to append earlier output without re-creating the entire log from memory.
2. **Use a tee wrapper for parent output.** Wrap `sys.stdout` and `sys.stderr` so every `[REGRESS]` or `[COVERAGE]` message is printed to the terminal and written to `run.log` / `coverage.log`. Give the wrapper a `fileno()` that returns the original stream fd, then restore the original streams in `finally`.
3. **Use real temporary files for child output.** `io.StringIO` cannot be passed to `subprocess` as stdout because it has no fd. Use `tempfile.TemporaryFile(mode="w+", encoding="utf-8", errors="replace")`, read after the child exits, and append that text to the archive log. This also keeps parallel regress build groups uninterleaved.
4. **Extend non-sim stage capture explicitly.** `run_block_stage()` must accept an output stream if quiet stages need logs. If `quiet=True`, the subprocess stdout is currently `subprocess.DEVNULL`; without an output stream, the child vcover/pydoit output cannot be archived.
5. **Point the summary to its own log.** Add a stable field such as `"log": "build/_regress/<timestamp>/run.log"` or `"log": "build/_coverage/<timestamp>/coverage.log"` in `summary.json`.
6. **Keep dry-run semantics clear.** Either skip archive creation for `--dry-run`, or document that dry-run creates a plan-only archive. Do not leave it ambiguous.

## Coverage archive metadata

`summary.json` should include at least:

```json
{
  "task": "coverage",
  "mode": {
    "latest": false,
    "rank": false,
    "all_cfg": false
  },
  "finished": "YYYY-MM-DDTHH:MM:SS",
  "duration_s": 12.3,
  "builds": [
    {
      "label": "block[cfgA]",
      "block": "block",
      "cfg": "cfgA",
      "seed_ucdbs": 14,
      "merged_ucdb": "build/block/cfgA/coverage/block_merged.ucdb",
      "report": "build/block/cfgA/coverage/block_merged.rpt",
      "html": "build/block/cfgA/coverage/html/block_merged/index.html",
      "total_coverage": "total coverage 87.2%",
      "status": "PASS"
    }
  ],
  "all_cfg": [],
  "log": "build/_coverage/<timestamp>/coverage.log"
}
```

For `rank` mode, include per-test seed counts, skipped tests, and the ranktest status. For `all-cfg`, include inputs, merged UCDB path, report path, HTML path, and total coverage line.

## What to copy physically

- **Default:** copy text `.rpt` reports and write summary metadata. This is small, greppable, and useful for review.
- **Optional:** copy merged UCDB files when the archive must survive `doit clear` or when a reviewer needs to re-render reports locally.
- **Usually unnecessary:** copying per-seed UCDBs or HTML trees. HTML is report-generation output and can dominate archive size.

## Test surface

Add focused tests that avoid simulator side effects:

- monkeypatch child stage functions to write to the provided output stream;
- assert archive directory names and files exist;
- assert `summary.json` has the expected fields and `log` path;
- assert dry-run behavior does not create unrequested artifacts;
- give the archive root a parameter with a repo-root-aware default, e.g. `coverage_dir=None` falling back to `ROOT_COVERAGE` only when `repo_root == REPO_ROOT`; otherwise tmp-path tests can write into the real repository `build/` tree;
- update `test_cli_params.py` only if a new CLI flag is introduced.
