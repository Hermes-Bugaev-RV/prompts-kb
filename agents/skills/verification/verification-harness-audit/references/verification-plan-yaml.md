# Canonical Verification Plan YAML

Use this when the runner must generate or compare a verification plan instead of only a simulation report.

## Canonical file

Default canonical file:

```text
docs/verification_plan.yml
```

The file should be one machine-readable requirements document, not a generated report. Plan files should contain what the verification environment is expected to have; archives contain what actually happened.

The tracked `docs/verification_plan.yml` is edited by hand and may be a trimmed subset of the generated plan; `doit plan` writes its generated draft to `build/verification_plan.yml` (gitignored). Validate the canonical file before comparing: `summary` counters must match its own rows, every requirement must reference a declared module/build/test, IDs must be unique. A hand-trimmed plan without requirement rows for a declared module is legal — those modules are simply not checked.

## Required sections

```yaml
version: 1
plan_id: "vpo-verification-plan"

summary:
  modules: 14
  builds: 50
  tests: 165

rtl_modules:
  - id: "w25q_driver"
    environment_path: "tests/block/drivers/w25q_driver"
    coverage_target_percent: 90.0
    required_builds:
      - "default"
      - "clk1k"
    required_tests:
      - "w25q_driver_test_crt_pos_01"

requirements:
  - id: "VP-486aa3e36248"
    module_id: "w25q_driver"
    build_id: "default"
    test_id: "w25q_driver_test_crt_pos_01"
    coverage_target_percent: 90.0
    required: true
```

## Field meanings

| Field | Meaning |
|---|---|
| `rtl_modules[].id` | logical RTL/test-environment module name used for comparison |
| `rtl_modules[].environment_path` | path to the test environment directory; useful traceability |
| `rtl_modules[].coverage_target_percent` | required merged coverage target for that module |
| `requirements[].module_id` | module being checked |
| `requirements[].build_id` | build/configuration being checked |
| `requirements[].test_id` | executable test required for that module/build |
| `requirements[].coverage_target_percent` | target inherited from module unless per-requirement targets are introduced |
| `requirements[].required` | explicit requirement flag; avoids ambiguity when optional tests appear later |

Optional fields should not be required unless they carry real comparison value: `rtl_files`, `feature_id`, `notes`, `status`, or `actual_coverage_percent`. Do not store actual coverage in the canonical plan unless the plan is regenerated as an explicit sign-off snapshot.

## Archive selection

The plan carries no archive metadata: selecting archives is the comparison task's job. It picks exactly one timestamp archive per source (latest by directory name, or an explicit pin), because comparing against all archives mixes runs from different times. Use all archives only for history/trend analysis, not for the plan-compliance verdict. Read `summary.json` inside the selected regress archive and `summary.json` inside the selected coverage archive.

## Runner commands

Typical commands:

```bash
doit plan
doit plan --dry-run
doit plan -b tests/block/drivers/w25q_driver
doit plan -b tests/block/drivers/w25q_driver -c default
doit plan --coverage-target 95
```

Env overrides: `PLAN_FILE` sets the default plan path, `PLAN_COVERAGE_TARGET` sets the default coverage target.

Comparison commands:

```bash
doit check_plan                                                  # canonical plan + latest archives
doit check_plan --plan build/verification_plan.yml               # generated draft instead
doit check_plan --regress 20261225-142213-208 --coverage 20261225-143439-033
doit check_plan --no-fail                                        # report only, exit 0
doit check_plan --json                                           # full report on stdout
```

Env override: `CHECK_PLAN_FILE` sets the default plan for `check_plan`.

The task name is `check_plan`, not `check-plan`: pydoit derives a top-level task name from the `task_*` function name and rejects a `name` field on non-subtasks. The report goes to `build/_check_plan/<timestamp>/summary.{txt,json}`.

## Implementation checklist

1. Add `task_<name>()` in root `dodo.py`.
2. Add parameter factory in `cli_params.py`.
3. Add logic module under `dispatch/`.
4. Put only the canonical output path in `paths.py` (`ROOT_PLAN`); keep task-specific defaults and comparison metadata in the task module, for example `DEFAULT_PLAN_COVERAGE_TARGET` and `PLAN_COMPARE_SOURCES` in `dispatch/plan.py`.
5. Use `collect_environment()` from `scan.py` for environments/builds/tests.
6. Filter abstract/base tests before writing requirements.
7. Preserve existing manual `coverage_target_percent` values from an existing plan file.
8. Add focused unit tests for counts, filtering, target preservation, and YAML validity if YAML is available.
9. Smoke-test the command and generated file before committing.

## Comparison mapping to archives

For regression comparison, match:

| Plan field | Archive field |
|---|---|
| `module_id` | environment/block name in `summary.json` |
| `build_id` | `cfg` in `summary.json` |
| `test_id` | `test` in `summary.json` |
| `coverage_target_percent` | parsed total percentage from coverage reports |

The comparison script should report statuses such as `PASS`, `MISSING`, or `BELOW_TARGET`; the plan itself should stay requirements-only.

Implemented rules in `dispatch/check_plan.py`:

- Coverage is a module-level verdict. A module with several builds uses its `all_cfg_results` entry (requires `doit coverage --all-cfg`); a single-build module uses its merged `results` entry. Per-build numbers stay informational — bins reachable only on other parameter values otherwise produce permanent `BELOW_TARGET`.
- Requirement status is the worst of the regress status and the coverage status, ordered `FAIL` > `MISSING` > `BELOW_TARGET` > `NO_COVERAGE` > `PASS`. Rows with `required: false` are reported but do not affect the verdict.
- Comparison is strictly plan-driven: modules, builds or tests absent from the plan are never checked. Runner-side exclusions such as `REGRESS_DEFAULT_EXCLUDE` belong to `doit regress`, not to the comparison.
- Archives record run scope (`scope` in both summaries) and explicit `block`/`cfg` in coverage entries; read them when present and fall back to parsing the `block[cfg]` label for older archives.
- Warnings: `PARTIAL_ARCHIVE` (regress archive lacks modules the plan requires) and `STALE_COVERAGE` (coverage archive older than the regress archive).
