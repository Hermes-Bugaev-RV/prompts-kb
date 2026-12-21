# Static checks for a bench owned by an external runner

Use when the block's compile lists live in a runner (`tb_defs.py` + `dodo.py`, `Makefile`, `qsim.tcl`), so `scripts/validate_uvm_tb.py` cannot be used: it fails on shape (runner files present, layout deviations) rather than on quality. Every command below was executed against a real block bench and its output is what a healthy run looks like.

## 1. Runner-side resolution: `doit env`

```bash
cd <repo> && TB_DIR=$PWD/tests/block/<path>/<block> [QSIM_BUILD=<cfg>] python3 -m doit -f <runner> env
```

Read two things:

- every entry under `IF_FILES / PKG_FILES / TB_FILES` must be `[OK]` (a `MISSING` RTL entry is normal while the DUT is an absent submodule);
- `include-зависимости file_dep: [IF I,] PKG N, TB M` (or the runner's equivalent) must equal the count of **distinct non-UVM `include` names** in the tree. Unresolved includes are dropped silently, so cross-check by hand:

```bash
cd <block> && grep -rho '`include "[^"]*"' --include='*.sv' --include='*.svh' . \
  | sed 's/`include "//;s/"//' | sort -u \
  | while read n; do case "$n" in uvm_macros.svh) continue;; esac; \
      find . -name "$n" -print -quit | grep -q . && echo "OK $n" || echo "MISS $n"; done
```

The `*_sva.sv` module belongs to `TB_FILES`, not `IF_FILES`: `compile_if` has no `-L mtiUvm`, while `compile_tb` does. `doit env` should print it under `TB_FILES` and keep `interfaces/<iface>_if.sv` as the only `IF_FILES` entry. The `bind` statement stays in `tb_top.sv`, which is compiled after the SVA module.

## 2. pyslang full compile against `assets/uvm_min_stub/`

`scripts/pyslang_check.py <block-dir> ...` automates this section: it execs the block's `tb_defs.py` with `TB_DIR`/`SRC_DIR`, resolves `*_INCDIRS` and `TB_DEFINES`, synthesises a compile-only DUT stub from the `tb_top` instantiation (every port `input`, every parameter `0`) and compiles `uvm_pkg` → interfaces → packages → TB files in vlog order. Baseline with it before a mass edit; a diagnostic is then attributable to the edit. If the working tree already carries your edits, baseline against the pristine tree without stashing: `git worktree add <scratch> HEAD`, run the same contour inside the worktree, and diff the two diagnostic sets - anything present in both is pre-existing stub or RTL shape, only the delta belongs to the edit. Remove the worktree (`git worktree remove <scratch> --force`) before reporting.

To do it by hand, copy `assets/uvm_min_stub/{uvm_macros.svh,uvm_pkg.sv}` plus a stub DUT module into scratch (`/root/work/<check>/`), then compile in vlog order:

```python
import pyslang
from pyslang import Bag, ast, parsing, syntax, DiagnosticEngine, TextDiagnosticClient

bag = Bag()
po = parsing.PreprocessorOptions()
po.additionalIncludePaths = [<uvm stub dir>, <pkg>, <agents/<iface>_agent>, <env>, <sequences>, <tests>]
po.predefines = ["CRC32_POLY_VAL=32'hEDB88320", ...]   # the runner's TB_DEFINES
bag.preprocessorOptions = po

sm = pyslang.SourceManager()          # required: fromFile(path, sourceManager, options)
comp = ast.Compilation(bag)
for path in [uvm_pkg.sv, dut_stub.sv, <iface>.sv, pkg1.sv, pkg2.sv, <iface>_sva.sv, tb_top.sv]:
    comp.addSyntaxTree(syntax.SyntaxTree.fromFile(str(path), sm, bag))

engine = DiagnosticEngine(sm)          # takes the SourceManager, not empty
client = TextDiagnosticClient()
engine.addClient(client)
for d in comp.getAllDiagnostics():
    if d.isError() or "VirtualArgNameMismatch" in str(d.code):
        engine.issue(d)
print(client.getString())
```

Policy:

- promote `DiagCode(VirtualArgNameMismatch)` — QuestaSim answers `vlog-2911`; match on `str(diag.code)` because `DiagCode` exposes no named members;
- ignore `DiagCode(MissingTimeScale)`: a package without its own `` `timescale `` is a repo property, `vlog` accepts it;
- a diagnostic naming a `uvm_*` symbol is a **stub** gap → extend `assets/uvm_min_stub/`; a diagnostic pointing into bench files is a real defect.

Stub-gap traps that cost iterations when the stub is written from scratch:

| Symptom | Missing in stub |
|---|---|
| `no member named 'type_id' in class 'uvm_sequencer'` | `typedef uvm_component_registry #(...) type_id;` inside the parameterized `uvm_sequencer` |
| `no member named 'connect' in 'uvm_seq_item_pull_port'` | `virtual function void connect(uvm_component provider);` |
| `no member named 'start' in <typed seq>` | `start(uvm_sequencer_base ...)` — base class, not `uvm_sequencer #(item)` |
| `pure virtual methods can only be declared in virtual classes` | `virtual class uvm_subscriber #(type T)` |
| `VirtualArgTypeMismatch` on `start_item/finish_item` | `uvm_sequence #(REQ)` must not re-declare them with `REQ` |
| `no member named 'get_children'` | `get_children(ref uvm_component children[$])` in `uvm_component` |
| `no member named 'set_server' in class 'uvm_report_server'` | `set_server`, `compose_message`, `uvm_default_report_server` - required by any custom report server |

Not every unknown-macro diagnostic is a stub gap: `` `uvm_warning `` is forbidden by the TB Verible profile, so pyslang flagging it names a bench violation to fix, not a macro to add to `uvm_macros.svh`. Check a flagged macro against `assets/tb.verible_lint` before extending the stub.

## 3. Verible with the TB profile

`verible-verilog-lint` has **no include-dir flag**, so flat `` `include `` names only resolve if everything sits in one directory:

```bash
mkdir -p /root/work/chk/flat
cp <block>/{interfaces,pkg}/*.sv <block>/tb_top.sv \
   <block>/{agents/*,env,sequences,tests,pkg}/*.svh <uvm stub>/uvm_macros.svh /root/work/chk/flat/
cd /root/work/chk/flat && verible-verilog-lint --rules_config=<skill>/assets/tb.verible_lint *.sv *.svh
```

Empty output = clean (exit `0`). Negative-control the profile once per session — a scratch file with a tab and `BadName` must produce `no-tabs` + `signal-name-style`, otherwise an empty run proves nothing.

## 4. Verilator on the hardware shell only

```bash
verilator --lint-only --timing -Wno-fatal -Wno-MULTITOP --top-module <iface>_if \
  interfaces/<iface>_if.sv <scratch>/dut_stub.sv
```

The UVM packages never go through Verilator — only the interface + DUT stub. The `*_sva.sv` module imports `uvm_pkg` and is deliberately outside this shell check; keep `*_if.sv` UVM-free so it stays inside.

## 5. Discovery consumers after a rename

`doit scan -b <block>` and `doit regress -b <block> --dry-run` must agree on the runnable test count (summed across active `BUILDS` when the block defines multiple parameter builds). See SKILL.md “Restructuring an Existing Bench Directory”, step 1: extension-based scanners lose every `.svh`-only class and report `tests: 0` while still exiting `0`.

## 6. Behavioral cross-check when no simulator is available

The contours above prove shape, not arithmetic: with QuestaSim absent (or the DUT living in an unchecked-out submodule) the latency numbers and the `check_*` indices of the directed tests stay unverified. Cheap third contour, entirely in scratch:

1. Write a throwaway Python model of the DUT with plain `always_ff` semantics — nonblocking updates (`old_q1 = q1; q1 = in; q2 = old_q1`), `X` as a sentinel value, and `!==`/`===` comparisons made explicit.
2. Mirror `env/<dut>_predictor.svh` in the same file and compare model and predictor on **every** cycle.
3. Encode the exact item list of each directed test (`(level, reset)` tuples, plus the off-edge item) and assert every `check_*` sits at the cycle where the test expects it (`check@N` = the value after item N).
4. Re-evaluate the SVA formulations in that same model: the sample at edge k carries `reset(k)`, `enable(k)` and the value the DUT produced at edge k-1, so an input→output property compiles to an implication on the *next* output. Encode the properties as written (`reset |=> !tick`, `enable === 0 |=> !tick`, `tick |=> !tick`, `(!reset && enable) |=> tick`) and negative-control the same-cycle variants (`reset |-> !tick`, `tick |-> enable`): they must fail exactly at the cycle where the live log reported `UVM_ERROR`, and at the first edge where the output is still X. A pass in one form and a failure in the other is the whole diagnosis of a sampling-convention bug.

It catches off-by-one in the latency arithmetic, a `reset`/`level` argument swap in a helper call, a missing or extra idle cycle, and a check index derived from the wrong item count. Run the stress sequence too with a fixed seed and the same generator ranges, asserting zero model mismatches **and** a non-zero number of output changes, so the stimulus is proven live. Report the result as an internal consistency check of the bench — it does not prove the DUT.
