---
name: verification-harness-audit
description: "Use when auditing the verification runner or coverage flow."
version: 0.1.0
author: Roman Bugaev, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Verification, QuestaSim, Coverage, Automation]
    related_skills: [building-uvm-block-env]
    requires_toolsets: [terminal, file]
---

# Auditing and Designing the Verification Runner / Coverage Flow

Covers the runner layer of a verification repository: `dodo.py` tasks, `scripts/py/dispatch/*`, `scripts/py/qsim/*`, `scripts/tcl/qsim.tcl`, coverage storage and merge, regression and seed handling, run archive. For the UVM bench itself (interfaces, agents, tests, SVA, covergroup collectors) load `building-uvm-block-env` instead.

## When to Use

- Evaluating a proposal to change the runner, coverage storage/merge, seed handling, regression or reporting: is it worth implementing, what is the cost, what are the alternatives.
- Auditing why coverage is incomplete, overwritten, or not accumulating across runs/seeds/builds.
- Designing a new coverage task, report flow, or run-archive policy.
- **Don't use for:** writing or fixing RTL or UVM bench components (`building-uvm-block-env`).

## Always-on Rules

1. **Diagnostic first — no repo edits until explicit confirmation.** On analysis/proposal requests: read code, run read-only probes, then answer with a verdict and a proposed plan. Do not patch files, create branches, or run tasks that overwrite existing artifacts (`doit coverage` deletes the old `<block>_merged.ucdb` before calling vcover — a probe on a machine with a broken `vcover` destroys collected coverage).
2. **Verdict first, then evidence.** Lead with whether the idea makes sense and under which conditions. Then: what exists now (with `path:line`), what the proposal gives and what it costs, when it is worth it, a minimal design if it is, cheaper alternatives, and 2–3 targeted questions. Tables for goal/cost comparisons. Give real criticism, not validation — "can vs should".
3. **Ground every claim in repository files or installed-tool help, never memory.** Read the actual dispatch/qsim/tcl code paths; verify tool options against the installed binaries and quote the result; take size/time estimates from real artifacts, not guesses.
4. **Read-only probes must leave the working tree clean.** `vsim` writes `transcript` into cwd even for a `help` command. Run probes from the scratch directory (or delete the file afterwards) and check for stray artifacts (e.g. `ls transcript modelsim.ini`) before finishing.
5. **Name the missing goal when the proposal is ambiguous.** A request like "store coverage per seed" usually hides one of three different goals — accumulation for closure, seed-contribution/saturation analysis, or traceability. Design differs per goal; ask which one is primary instead of guessing.
6. **When the user runs the analysis as an `lplan` alignment round, follow the proposal protocol.** Numbered proposals sorted by architectural impact; the visible line is only the recommendation, with rationale and alternatives A/B/C in collapsed spoilers (Hermes desktop: one HTML file under gitignored `_no-commit/` inlined with `::preview{file="..."}` and `<ol start="<first open number>">` for carried-over items). Items stay Open until accepted; never renumber an open item; after feedback the reply opens with a one-line interpretation + tally of open items; an accepted decision is binding on later proposals — re-scope a later alternative that conflicts with it (e.g. "regress остаётся без изменений" vs an alternative editing `regress.py`) instead of silently keeping the conflicting change surface. Amendments such as "with potential for X" or "ensure Y still works" become design constraints on the accepted decision, not new open proposals.

## Procedure

1. **Trace the flow end to end before judging.** Read, in order: root `dodo.py` → `dispatch/cli_params.py` → `dispatch/<task>.py` → `dispatch/engine.py` → `scripts/py/dodo.py` → `qsim/sim.py`, `qsim/coverage.py`, `qsim/contract.py` → `scripts/tcl/qsim.tcl`; plus `scripts/py/tb_defs_common.py` (archive/prune helpers) and `docs/commands.md`. Map five things precisely:
   - what file/artifact is created per run and where;
   - what is deleted or overwritten **before** each run;
   - what globs/filters a merge or report task picks up as inputs;
   - what retention removes and what survives `clear`;
   - where stdout/stderr actually goes: parent task prints, child stage subprocess streams (`DEVNULL`, terminal, buffer, or log file), and per-test simulator logs.
2. **Check what the simulator/coverage tool already provides** before recommending custom storage or scripts. `vcover -help` lists subcommands (`merge`, `ranktest`, `testnames`, `report`, `diff`, ...); `vcover report -help` shows per-test extraction options; `coverage save` options come from `vsim -c -do "help coverage save; quit -f"`. `vcover` help runs without a licence; `vsim` help needs a working licence.
3. **Measure the cost from real build artifacts** (`du -sh build/*/coverage build/*/*/coverage`, `find build -name '*.ucdb'`), comparing the small databases against the report trees they generate. Never propose multiplying the dominant artifact.
4. **Evaluate against the goal, not the mechanism.** State what the proposed storage actually changes in the final merged coverage; if the answer is "nothing", say so. List the stale-data risk, retention needs and change surface (files and tests to touch).
5. **Deliver the structured answer** per the Always-on Rules and end with clarifying questions; implement only after the user confirms.

## Extending the Runner with a Verification-Plan Task

Use this when the requested artifact is a requirements file generated from `doit scan`, not a simulator report.

1. Put the task wrapper in root `dodo.py`, flags in `scripts/py/dispatch/cli_params.py`, and implementation in `scripts/py/dispatch/<task>.py`. Put only path defaults that other modules need (`ROOT_PLAN`) in `paths.py`; task-specific defaults and comparison-source metadata belong to the task module. CLI defaults read constants or env vars, not literals. Keep `dodo.py` thin.
2. Reuse `collect_environment()` from `scan.py`. Do not create a second test-discovery path: plan, `scan`, `regress`, and coverage comparison must share the same source of environments/builds/tests.
3. Store only requirements in the canonical plan: modules with required builds/tests and `coverage_target_percent`; flat `requirements` rows for comparison with `summary.json`. Actual coverage is read from archives later and should not be baked into the plan.
4. Exclude abstract/base UVM classes from executable requirements. Scan returns them as part of the inheritance graph, but regress does not run them.
5. RTL paths are optional traceability metadata. Do not require them for a scan-based plan unless coverage attribution or file-level comparison needs them.
6. Preserve hand-edited target coverage: parse existing plan targets before regenerating. If the project must work on Python 3.10 or avoid extra dependencies, do not make PyYAML a core dependency; use a narrow parser for the known canonical YAML shape.
7. Prefer stable IDs from `module_id|build_id|test_id` rather than sequential IDs. Sequential IDs churn when environments or tests are inserted and make plan diffs noisy.
8. Smoke-test the CLI in three modes: `--dry-run`, one block/build (`-b <env> -c <cfg>`), and full `doit plan`. Validate YAML either with `pytest.importorskip("yaml")` or by asserting canonical keys/counts.
9. Match the plan's inclusion policy with the archive being compared. If `scan` includes environments excluded from default `regress`, expose an explicit flag or document the mismatch before comparison.
10. Encode archive selection in `compare_sources` as explicit per-source artifact fields: `selection: latest_by_timestamp`, `root`, and either `summary_file` for regression or `report_glob` for coverage. Do not use a generic `pattern`: it conflates archive selection with artifact lookup.

Canonical YAML layout, commands, and comparison fields: `references/verification-plan-yaml.md`.

## Pitfalls

- **One UCDB per test is overwritten on every run; the flat merge takes the last seed of each test only.** Repeating `doit regress` with fresh random seeds does not accumulate coverage. Copying a UCDB per seed without changing the merge inputs is dead weight — merged coverage stays single-seed. Facts, layout options and Questa commands: `references/coverage-per-seed.md`.
- **A random seed is known only after the run, but the UCDB path is issued before it.** With `-sv_seed random` the effective seed is parsed from `sim.log`/`sim_seed.txt` after `vsim` exits, while `QSIM_COVERAGE_UCDB` is passed in the environment before start. Per-seed naming therefore needs either a post-run rename, a runner-generated explicit seed passed to `-sv_seed`, or `coverage save -testname <test>_<seed>`. When the runner resolves `random` to an integer, do it **after** the existing priority chain (`-s` → `QSIM_SEED` → `tb_defs.py` `SEED`/build `"seed"` → `random`) and pass an integer seed through untouched; note that `doit regress` passes `-s random` explicitly to the child `sim`, so regress overrides a `tb_defs.py` `SEED` by design — pin both paths with a test (`doit sim` with `SEED=42` in tb_defs still gets 42; `SEED="random"` becomes an integer written to `sim_seed.txt`/`meta.json`).
- **A UCDB is a file in QuestaSim 2024.1, not a directory.** Per-seed discovery that filters with `is_dir()` silently returns zero databases for real UCDBs, and directory-only removal (`remove_tree_best_effort`) no-ops on a file — a stale `<block>_merged.ucdb` stays in place before `vcover merge -out`. Accept both file and directory in seed enumeration and delete old databases with an unlink-capable helper.
- **`coverage save -onexit` into a nested path needs the parent directory to exist before `vsim`.** With `coverage/seeds/<test>/<seed>.ucdb`, a tcl script that only does `file mkdir $::COVERAGE_DIR` fails at exit with `** Error: (vsim-7) Failed to open UCDB file ... in write mode` (the test is marked FAIL by `Questa errors = 1`); add `file mkdir [file dirname $::COVERAGE_UCDB]` in `qsim_sim_coverage_args` and verify the flow end-to-end on a real test, not only with mocked `vcover`.
- **Long-lived per-seed coverage is a staleness trap — stale seeds can also *deflate* a rewritten covergroup.** UCDBs from an older RTL/TB version silently merge into the current report: when a covergroup is renamed or split (e.g. one mixed events group replaced by several per-event groups), the deleted type survives in the merged database from old seeds with its old ZERO bins and caps `TOTAL COVERGROUP COVERAGE` below 100% even though every fresh seed covers 100%. Read closure after a coverage rewrite with `doit coverage -b <block> --latest --all-cfg` (newest seed per test) or run `doit clear -b <block>` first; do not chase the ghost bins in the new code. Keep seed databases inside the build coverage directory (removed by `clear`/rebuild) or gate them by a build signature; copies in the run archive survive `doit clear`, and their retention deletes the whole run directory (including the copied UCDB) once the run count exceeds the limit.
- **Per-seed HTML/txt reports are prohibitive.** In a runner-owned bench the full `coverage/` directory is dominated by annotated HTML reports (tens of MB per build against ~16 KB per UCDB). Per-seed storage means UCDB only (txt on demand); `rpt` + `html` only for the merged result.
- **No machine-readable CRT marker exists in the repo.** Tests are CRT or directed only by naming convention (`*_crt_*`); filtering a feature by name pattern is fragile. Either apply the mechanism to all tests or add an explicit attribute.
- **Questa already has per-test/per-seed analysis primitives.** `vcover testnames <ucdb>` lists test names stored in a (merged) UCDB; `vcover report -testextract <name> -details <merged>` extracts one test's coverage (text only, not HTML) but only from a `vcover merge -testassociated` result — on a default-merged UCDB it fails with `vcover-6863 The coverage database is not a test-associated merge`, and duplicate TESTNAMEs in a test-associated merge collapse silently; give each seed a unique name (`coverage save -testname <test>_<seed>`) or use separate per-seed UCDBs with `vcover ranktest`/`vcover diff`, which need no test-associated merge. A UCDB also records test attributes (`vcover report -testattr -details`), including `SEED` and `VSIMARGS` even for `-sv_seed random` runs. Prefer these over a file forest for analysis-only goals.
- **A diagnostic probe is not read-only by default.** Apart from `transcript`, running the runner's `coverage`/`sim` tasks rewrites build artifacts. For capability checks use `vcover ... -help` and `vsim -c -do "help ...; quit -f"` from the scratch cwd.
- **An archive directory created after the run cannot save a full launch log.** For `doit regress`, the timestamp archive is created by `write_regress_summary()` only after all child runs finish. A `run.log` must be opened before the first child stage and closed in a `finally`; refactor the summary writer to accept an existing archive directory, or move archive creation earlier in `run_regress()`. Do not assume copying `summary.json` after the fact gives the launch log.
- **Quiet child stages produce no log unless the engine passes an output stream.** Non-`sim` stages such as `coverage_merge`, `coverage_rank`, and `coverage_merge_all` run through `run_block_stage()`; when `quiet=True`, child stdout is discarded (`subprocess.DEVNULL`) and stderr is merged into it. `-V` controls terminal visibility, not archive capture. Full coverage logs require extending `run_block_stage()` with an explicit `output`/log stream and passing it from the coverage dispatcher.
- **When extending a stage-runner signature, update every mock before relying on tests.** Grep the test tree for `fake_stage(...`, `fake_run(...`, or direct `run_block_stage` monkeypatches. A fake that still omits the new `output=...` parameter will raise `TypeError` even though the production code is correct. For subprocess capture use a real temporary file (`tempfile.TemporaryFile`), not `io.StringIO`, because `subprocess` writes to a file descriptor.
- **A stdout tee wrapper must remain fd-compatible.** If `sys.stdout` is replaced with a wrapper for `run.log`/`coverage.log`, implement `fileno()` that returns the original stream's fd. Without it, any child launched with `stdout=None` cannot inherit a real terminal fd and fails or loses output.
- **Do not duplicate simulator logs in a task archive by default.** Individual sim runs already archive `sim.log`, `sim_seed.txt`, `meta.json`, optional VCD, and optionally coverage UCDB under `build/_runs/<block>/<cfg>/<run_id>/`. For `regress`, the useful new artifact is the task-level stdout/stderr `run.log`; per-test `sim.log` should remain in the run archive and be referenced from the regression summary.
- **Separate archive classes by task unless the goal is a sign-off bundle.** Coverage and regression have different lifetimes and outputs. Default to `build/_regress/<timestamp>/` for regression and a new `build/_coverage/<timestamp>/` for coverage, each with `summary.txt`, `summary.json`, and a full task log. Put coverage inside the regression archive only if coverage is automatically run as part of the regression command.
- **Do not archive large UCDBs unless explicitly requested.** Merged coverage UCDBs can be sizable and duplicate artifacts already present in build directories. Archive structured summary metadata, paths, and small text `.rpt` reports by default; add UCDB/HTML copies only when the user wants a self-contained coverage package or the build directory will be cleared before review.
- **Design archive requests as three capture layers.** Parent task output (`[REGRESS]`/`[COVERAGE]` summary), child engine output (`[ROOT]`, pydoit stage, simulator/vcover output), and simulator artifact output (`sim.log`, coverage `.rpt`/UCDB/HTML). A request for a “full log” usually means layers 1–2; a request for coverage information usually needs structured metadata plus the child `vcover` output. See `references/regression-and-coverage-archives.md` for the concrete file layout and implementation checklist.
