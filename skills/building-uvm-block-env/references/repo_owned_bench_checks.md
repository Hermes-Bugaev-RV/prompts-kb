# Static checks for a bench owned by an external runner

Use when the block's compile lists live in a runner (`tb_defs.py` + `dodo.py`, `Makefile`, `qsim.tcl`), so `scripts/validate_uvm_tb.py` cannot be used: it fails on shape (runner files present, layout deviations) rather than on quality. Every command below was executed against a real block bench and its output is what a healthy run looks like.

## 1. Runner-side resolution: `doit env`

```bash
cd <repo> && TB_DIR=$PWD/tests/block/<path>/<block> python3 -m doit -f <runner> env
```

Read two things:

- every entry under `IF_FILES / PKG_FILES / TB_FILES` must be `[OK]` (a `MISSING` RTL entry is normal while the DUT is an absent submodule);
- `include-зависимости file_dep: PKG N, TB M` (or the runner's equivalent) must equal the count of **distinct non-UVM `include` names** in the tree. Unresolved includes are dropped silently, so cross-check by hand:

```bash
cd <block> && grep -rho '`include "[^"]*"' --include='*.sv' --include='*.svh' . \
  | sed 's/`include "//;s/"//' | sort -u \
  | while read n; do case "$n" in uvm_macros.svh) continue;; esac; \
      find . -name "$n" -print -quit | grep -q . && echo "OK $n" || echo "MISS $n"; done
```

## 2. pyslang full compile against `assets/uvm_min_stub/`

Copy `assets/uvm_min_stub/{uvm_macros.svh,uvm_pkg.sv}` plus a stub DUT module into scratch (`/root/work/<check>/`), then compile in vlog order:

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
for path in [uvm_pkg.sv, dut_stub.sv, <iface>.sv, pkg1.sv, pkg2.sv, tb_top.sv]:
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

The UVM packages never go through Verilator — only the interface + DUT stub.

## 5. Discovery consumers after a rename

`doit scan -b <block>` and `doit regress -b <block> --dry-run` must agree on the test count. See SKILL.md “Restructuring an Existing Bench Directory”, step 1: extension-based scanners lose every `.svh`-only class and report `tests: 0` while still exiting `0`.
