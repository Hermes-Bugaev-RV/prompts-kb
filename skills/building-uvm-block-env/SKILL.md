---
name: building-uvm-block-env
description: "Use when building or restructuring UVM 1.2 block benches."
version: 0.4.0
author: Roman Bugaev, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [SystemVerilog, UVM, Verification, QuestaSim, Testbench]
    related_skills: [verification-harness-audit]
    requires_toolsets: [terminal, file]
---

# Building Standalone UVM 1.2 Block Environments

Build self-contained black-box **SystemVerilog / UVM 1.2** verification environments targeting **QuestaSim 2021.1+** from a module header (`.sv`) or text specification without access to RTL or a running QuestaSim licence. Enforces a mandatory specification clarification gate before file creation, zero build/runner clutter in the workspace, and dual-contour static verification (`pyslang` + `svsa`).

## When to Use

- Generating a standalone block-level UVM 1.2 testbench from a `.sv` port header or functional specification.
- Building reusable UVM agents, predictors (`Pure SV` or `C++17 DPI-C`), scoreboards, SVA modules, and directed/random test suites from scratch.
- **Don't use for:** auditing or fixing the runner itself (`dodo.py` internals, `Makefile`, `qsim.tcl`), linting synthesis/Quartus RTL trees — load `verification-harness-audit` instead. Restructuring a bench directory that a runner owns **is** in scope here: see "Restructuring an Existing Bench Directory" and the runner-owned verification block in How to Run.
- **Target repo already has a runner:** when `tests/block/dodo.py` and a per-block `tb_defs.py` exist, the bench belongs to that runner — deliver the wired block directory (`tb_defs.py`, `wave.do`, packages) and read this skill's ban on runner files as applying to standalone `<dut>_uvm_tb/` deliveries only. The QuestaSim invariants, the TB Verible profile, the clarification gate and the Latin-runtime-strings rule still apply there.

## Prerequisites

- Python 3.10+ with `pyslang` (`12.1.0+`) installed in the execution environment.
- `svsa` CLI (`/usr/local/bin/svsa` in the `fpga-env` container) backed by `verible-verilog-lint` and `verilator` (`5.052+`).
- `g++` supporting `-std=c++17` (required only when `ref_model/*.cpp` DPI-C mode is selected).
- Scratch space with `exec` permissions (`~/work` inside the Hermes Docker sandbox, avoiding `/tmp` `noexec` and 512 MB limits).

## How to Run

Invoke the dual-contour validator via `terminal` after generating `<dut>_uvm_tb/`:

```bash
SKILL_DIR="/root/.hermes/skills/verification/building-uvm-block-env"
[ -d "$SKILL_DIR" ] || SKILL_DIR="${HERMES_SKILL_DIR:-$HOME/.hermes/skills/verification/building-uvm-block-env}"
python3 "$SKILL_DIR/scripts/validate_uvm_tb.py" --tb-dir <dut>_uvm_tb --dut-spec <header.sv_or_spec.json>
```

If the user supplied only prose (no `.sv` header file in the repo), write the temporary JSON port spec inside `/root/work/<dut>_spec.json` (never inside `<dut>_uvm_tb/` or the user's repo) and pass it to `--dut-spec`, then delete `/root/work/<dut>_spec.json` when finished.

**Bench owned by an external runner (`dodo.py` + `tb_defs.py`, `Makefile`, `qsim.tcl` — anything that already owns the compile lists): do NOT run `validate_uvm_tb.py`.** Its hygiene stage rejects the runner files and its layout stage rejects every allowed deviation from Layout Decisions, so it fails on shape rather than on quality. Verify the same contours by hand, from scratch space only:

1. `TB_DIR=<block> doit -f tests/block/dodo.py env` — the `include-зависимости file_dep: PKG N, TB M` line proves every `` `include `` resolves through the declared `*_INCDIRS` (an unresolved include is silently dropped, so compare N with the distinct non-UVM include names in the tree).
2. pyslang harness in `/root/work/<check>/`: local `uvm_pkg.sv` + `uvm_macros.svh` stub, a stub DUT module, then `SyntaxTree.fromFile(path, SourceManager(), bag)` + `Compilation(bag)` in vlog order with `preprocessorOptions.additionalIncludePaths`/`predefines`. pyslang 12 API: `pyslang.ast`/`pyslang.syntax`/`pyslang.parsing`, `DiagnosticEngine(sourceManager)`; treat `VirtualArgNameMismatch` as an error, and ignore `MissingTimeScale` (packages without `` `timescale `` are repo-level, not a `vlog` reject). A bench-verified stub (macros + package) already exists at `assets/uvm_min_stub/` — copy it to scratch instead of writing a new one, and extend it only where a diagnostic names a `uvm_*` member. Full commands, stub-gap list and expected diagnostics: `references/repo_owned_bench_checks.md`.
3. `verible-verilog-lint --rules_config=<skill>/assets/tb.verible_lint` has **no include-dir flag**: copy/symlink every `.sv`/`.svh` plus `uvm_macros.svh` into one flat scratch dir and lint there, otherwise every `` `include `` fails resolution. Negative-control the profile once (a tab + `BadName` must produce `no-tabs`/`signal-name-style`) before trusting an empty output.

## Procedure

1. **Inventory inputs and expose specification gaps.**
   - Read the external `.sv` module header via `read_file` (if provided) and load `references/spec_gaps_and_vplan.md` via `skill_view`.
   - Group every port into clocks/CDC, resets, streaming/handshake buses, CSR/register interfaces, interrupts, and power/enable signals; list every underspecified timing, protocol, error, or reset rule.
   - *Completion criterion:* complete interface inventory and explicit list of open specification questions assembled; zero files written.

2. **Enforce Hard Clarification & Architecture Gate (STOP before writing files).**
   - If ANY protocol or behavioral detail is ambiguous (reset polarity/sync, `valid/ready` latency or backpressure, CSR map/access policies, error flag semantics, arbitration policy, CDC clock ratios, IRQ clear behavior), **halt generation immediately**.
   - Call `clarify` with up to 5 grouped questions (put the recommended hardware default FIRST in `choices`; never enumerate choices inside question prose).
   - Present a compact 10–15 line **Architecture Passport** in chat: agent list (`ACTIVE` master / `ACTIVE` responder / `PASSIVE`), `Pure SV` (~85% default) vs `C++17 DPI-C` (~15% math/DSP/crypto/codecs) scoreboard rationale, SVA modules, and exact test list.
   - *Completion criterion:* user answers/confirmations received; **zero files created in the workspace prior to confirmation**.

3. **Generate the self-contained UVM 1.2 bench (`Zero Build / Zero Litter`).**
   - Load `references/questa_uvm_patterns.md` via `skill_view`. Load `references/dpi_c_guide.md` **only** when `C++17 DPI-C` mode was approved.
   - Author `<dut>_uvm_tb/` via `write_file` strictly following this canonical layout (one `<iface>` set per DUT protocol interface; omit `<dut>_vsequencer.svh` if `< 2` active stimulus agents; omit `ref_model/` unless DPI-C is chosen; omit `ral/` unless the DUT exposes CSRs requiring a UVM RAL model):

     ```text
     <dut>_uvm_tb/
     ├── interfaces/                              # Per-interface SV shells + standalone SVA modules
     │   ├── <iface>_if.sv                        # Signals, modports, input-only mon_cb, reset_req
     │   └── <iface>_sva.sv                       # Protocol SVA module (bound to tb_top / u_dut, never inside interface)
     ├── agents/
     │   └── <iface>_agent/                       # Self-contained agent per interface (0 external VIPs)
     │       ├── <iface>_seq_item.svh
     │       ├── <iface>_cfg.svh
     │       ├── <iface>_driver.svh
     │       ├── <iface>_monitor.svh
     │       ├── <iface>_sequencer.svh
     │       └── <iface>_agent.svh
     ├── env/
     │   ├── <dut>_env_cfg.svh                    # Env config (assumptions, reset/CDC parameters, expected_transactions)
     │   ├── <dut>_predictor.svh                  # Pure SV reference model (or DPI-C wrapper)
     │   ├── <dut>_scoreboard.svh                 # Comparison queues, order/error checks, SCB_EMPTY/SCB_LEAK guards
     │   ├── <dut>_coverage.svh                   # Covergroups + cross coverage (uvm_subscriber)
     │   ├── [<dut>_vsequencer.svh]               # Optional: only when >= 2 active stimulus agents exist
     │   └── <dut>_env.svh                        # Agent assembly, TLM wiring, scoreboard, coverage
     ├── sequences/
     │   ├── <dut>_base_seq.svh                   # Base sequence / virtual sequence (no starting_phase)
     │   └── <dut>_seq_lib.svh                    # Positive, negative, corner, stress, reset-on-the-fly, IRQ, error
     ├── tests/
     │   ├── <dut>_base_test.svh                  # Abstract virtual class (no factory macro), objection + drain_time
     │   └── <dut>_tests.svh                      # Target test suite + header comment listing +UVM_TESTNAME options
     │                                            # (or <dut>_test_<name>.svh per test — see Layout Decisions)
     ├── pkg/
     │   └── <dut>_tb_pkg.sv                      # Main TB package (with exact QuestaSim vlog compile order comment)
     │                                            # (second pkg/<dut>_tests_pkg.sv allowed — see Layout Decisions)
     ├── [ref_model/]                             # Created ONLY when DPI-C mode is approved
     │   ├── <dut>_ref_model.h                    # Pure C++17 C-ABI declarations
     │   └── <dut>_ref_model.cpp                  # Pure C++17 extern "C" implementation
     ├── [ral/]                                   # Optional: CSR UVM RAL block/reg definitions
     └── tb_top.sv                                # Clocks (incl. CDC), combined rst_n, DUT, bind SVA, config_db, run_test()
     ```

   - Never create `Makefile`, `*.do`, `*.tcl`, `*.sh`, `dodo.py`, `tb_defs.py`, external VIPs, `dut_stub.sv`, or lint reports in the workspace.
   - *Completion criterion:* all bench source files written with LF endings, `vlog` compile order documented in `pkg/<dut>_tb_pkg.sv`, and available `+UVM_TESTNAME` targets documented in `tests/<dut>_tests.svh`.

4. **Run dual-contour static verification (`pyslang` + `svsa`) to exit code `0`.**
   - Execute `validate_uvm_tb.py` via `terminal`. It validates: (a) QuestaSim 2021.1 invariants, canonical directory/file layout, and zero-litter hygiene, (b) full `pyslang.ast.Compilation` against `assets/uvm_pkg_stub.sv` + `g++ -std=c++17 -fsyntax-only` for DPI-C, with the pyslang warnings QuestaSim rejects (`-Wvirtual-arg-name-mismatch` → `vlog-2911`) promoted to errors, (c) `svsa --only verible` across all `.sv` and `.svh` files, and (d) `svsa --only verilator --verilator-arg=--timing` on the generated hardware shell (`*_if.sv`, `bind *_sva.sv`, `dut_stub.sv`).
   - Fix every reported error or warning in `.sv`/`.svh`/`.cpp` via `patch` and re-run until `validate_uvm_tb.py` exits `0`.
   - *Completion criterion:* `validate_uvm_tb.py` returns `0` with all 4 stages `PASS` and zero scratch or build artifacts in the workspace.

## Layout Decisions (canon vs allowed deviations)

The tree in Procedure step 3 is the canon. Every item below may be deviated from with a stated reason, and the chosen shape must be recorded in the target repo's agent instructions (AGENTS.md or equivalent) so the next session does not "restore" the canon behind the user's back.

- **Files and names.** Included classes are `.svh`; compiled units (interface, SVA module, package, `tb_top`) stay `.sv`. Renaming `top_tb` → `tb_top` also touches `TOP_MODULE` in the runner's defs file (e.g. `tb_defs.py`) and the wave database (`wave.do`). Keep `` `include `` names flat and list every class directory in `PKG_INCDIRS`/`TB_INCDIRS`, so includes never depend on vlog's cwd.
- **Tests.** Canon is one `tests/<dut>_tests.svh` beside `<dut>_base_test.svh`. `<dut>_base_test.svh` plus one `<dut>_test_<name>.svh` per test is equally valid — prefer it when tests are read, edited and reviewed individually or the block already carries per-test history; the test package then enumerates them in its include list and `PKG_FILES` is unchanged.
- **Predictor vs scoreboard.** `env/<dut>_predictor.svh` owns the model (state, next-state, output synthesis); `env/<dut>_scoreboard.svh` owns queues, comparison and the verdict. When refactoring an existing bench, move the model verbatim, take its parameters from the same config object that goes to the DUT, and keep the reset hook (`on_reset`) in the scoreboard.
- **Packages.** Canon is one `pkg/<dut>_tb_pkg.sv`. A second package for tests and golden values is allowed when tests are a separate vlog unit: `PKG_FILES` order then matters and the tests package imports the environment package. Both shapes are fine — decide once, record it, do not oscillate.

## Restructuring an Existing Bench Directory

Layout Decisions fixes the target shape; this is the order that reaches it without a half-broken tree. Every step leaves the block loadable, and each rename is finished (sources **and** runner lists) before the next one starts.

1. **Inventory discovery consumers before moving anything.** The bench compiles from explicit `PKG_FILES`/`IF_FILES` lists, but repo scripts outside the block usually discover tests by file extension: `grep -rn 'endswith("\.sv")' --include='*.py' --include='*.tcl' .`. Renaming `.sv` → `.svh` turns every such scan into a silent empty list — `doit scan` answers `tests: 0` plus `WARNING: DEFAULT_TEST ... is not found among scanned test classes`, and `doit regress` (same scanner) plans zero runs while still exiting `0`. Widen the filter in the same change (one tuple constant such as `SV_SOURCE_SUFFIXES = (".sv", ".svh")`, not a second bare literal) and re-run both consumers.
2. **Move with `git mv`** so `git log --follow` survives; batch the whole rename set into one shell call rather than one tool call per file.
3. **Keep `` `include `` names flat and match the incdirs to the new tree.** `PKG_INCDIRS` must list every class directory (agent, env, sequences, tests, pkg). Flat names plus incdirs beat relative include paths: neither `vlog` nor a `dodo.py`-style `expand_include_deps` then depends on the cwd.
4. **Fix every mirror of the moved names:** `TOP_MODULE`, the wave database (`wave.do`), and comment-level mentions of the old top-module name — stale comments send the next session to files that no longer exist.
5. **Split the work into commits that each build.** A shape commit and a content commit (e.g. extracting the predictor) must not be tangled: snapshot the finished files to scratch, `git show HEAD:<old path> > <new path>` back into the moved location for the shape commit, commit, then restore the snapshot and commit the content change. Run pyslang + Verible between the two — the intermediate commit has to pass on its own.
6. **Verify with the runner, not by eye:** `TB_DIR=<block> doit -f <runner> env` (include count equals the distinct non-UVM include names), `doit scan -b <block>` (expected tests, no DEFAULT_TEST warning), `doit regress -b <block> --dry-run` (same count), then the static contours from How to Run. An abstract base test declared `virtual class` without a factory macro legitimately does not appear in a scan of factory-registered classes — report it, do not "fix" it by registering the base.

## Pitfalls

- **Cyrillic in runtime strings breaks QuestaSim on Windows.** Keep Cyrillic strictly inside comments (`//`, `/* */`); write all `uvm_*`, `$display`, `$sformatf`, and `$error` string literals in ASCII English.
- **Binding an SVA module into an interface instance breaks `virtual interface` assignment (IEEE 1800 §25.9).** Never write `bind s_vif <iface>_sva ...` — bind SVA modules into `tb_top` (`bind tb_top <iface>_sva ...`) or the DUT module/instance so `s_vif` remains assignable to `uvm_config_db#(virtual <iface>_if)`.
- **Clocking block `output` on shared/DUT-driven signals triggers `(vsim-7033)`.** Never declare a non-`wire` interface signal as `output` in a `clocking` block if any instance of that interface connects that signal to a DUT `output`/`inout` port or `assign`/`always_comb` in `tb_top`. Keep `mon_cb` input-only and drive through directional `modport`s with `@(posedge clk)` non-blocking assignments.
- **Factory macros on abstract classes fail elaboration.** Mark abstract bases `virtual class` without `` `uvm_component_utils ``; implement every ancestor `pure virtual` method in concrete registered subclasses.
- **Unmanaged reset or vacuous scoreboards hide dead benches.** Never `force` reset; combine `vif.reset_req` with `rst_seq` in `tb_top`, abort in-flight driver/monitor items on reset, flush pending expectations via an explicit scoreboard reset hook, enforce `SCB_EMPTY` when `checked_count() < expected_transactions`, and print a 1-line `UVM_LOW` bus counter summary in every monitor's `check_phase`.
- **pyslang warns where `vlog` errors, so an error-only diagnostic filter passes a bench QuestaSim will refuse.** An overriding virtual method whose argument name differs from the base class (`write(item_t item)` against `uvm_subscriber::write(T t)`, `check_phase(uvm_phase ph)` against `phase`) produces `DiagCode(VirtualArgNameMismatch)` with `isError() == False`, and `vlog` answers with `vlog-2911` plus two "does not override pure virtual" follow-ups. Stage 2 promotes that code through `PROMOTED_WARNINGS` — a new hard QuestaSim contract belongs in that dict, not in a post-filter of the rendered report. `pyslang.DiagCode` exposes no named enum members, so match on `str(diag.code)` (`DiagCode(VirtualArgNameMismatch)`); `Diagnostic` has `code`, `isError()`, `location`, `args`, `ranges`, `symbol` and no `isWarning()`.
- **Verible first-pass traps.** Match `var = cls::type_id::create("var", this)` variable names, suffix constraints `*_c` and enum/struct typedefs `*_e`/`*_t`, omit `;` after `` `uvm_info ``/`` `uvm_*_utils ``, comment every `` `endif // MACRO ``, and use explicit `begin...end` blocks. Constraint names must *end* with `_c` (profile regex `([a-z0-9]+_)+c`), so the familiar `c_idle_cycles` form is rejected; package-level `localparam`s never go into a loose `.svh` (Verible lints the include file standalone); `` `uvm_warning `` is forbidden and its `uvm_report_warning` substitute trips a Verible preprocessing error — restructure the branch instead of fighting the linter (detail in `references/questa_uvm_patterns.md` §1.2).

## Verification

- Confirm zero files were written before `clarify` completed when spec gaps existed.
- Confirm `validate_uvm_tb.py --tb-dir <dut>_uvm_tb --dut-spec <spec>` exits with code `0` (`[1/4]` through `[4/4]` all `PASS`).
- Confirm a deliberately renamed virtual-method argument (negative control: `write(item_t item)`, `check_phase(uvm_phase ph)`) makes stage `[2/4]` report `[VLOG_2911]` and `validate_uvm_tb.py` exit `1` instead of passing silently.
- Confirm `search_files(pattern='*', target='files', path='<dut>_uvm_tb')` contains exclusively `.sv`/`.svh` (and `ref_model/*.cpp`/`.h` only in DPI-C mode).
