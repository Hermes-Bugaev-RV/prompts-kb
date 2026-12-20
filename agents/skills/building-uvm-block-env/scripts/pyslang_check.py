#!/usr/bin/env python3
"""pyslang compile contour for a runner-owned UVM block bench.

Usage:
    python3 pyslang_check.py BLOCK_DIR [BLOCK_DIR ...]

Execs the block's tb_defs.py (TB_DIR/SRC_DIR injected), then compiles uvm_pkg stub ->
IF_FILES -> PKG_FILES -> TB_FILES in vlog order with *_INCDIRS as include paths and
TB_DEFINES as predefines. The DUT stub is synthesised from the tb_top instantiation
(every port input, every parameter 0), so no checked-out RTL submodule is required.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import pyslang
from pyslang import Bag, ast, parsing, syntax, DiagnosticEngine, TextDiagnosticClient

STUB = Path(__file__).resolve().parents[1] / "assets" / "uvm_min_stub"
WORK = Path(os.environ.get("UVMB_CHECK_WORK", Path.home() / "work" / "uvm_static_check"))


def _balanced(text: str, start: int) -> tuple[str, int]:
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "(":
            depth += 1
        elif text[i] == ")":
            depth -= 1
            if depth == 0:
                return text[start + 1:i], i + 1
    return "", len(text)


def _instantiation(text: str, module: str) -> tuple[list[str], list[str]]:
    """Возвращает имена параметров и именованных портов инстанса module."""
    for match in re.finditer(rf"\b{re.escape(module)}\b", text):
        i = match.end()
        while i < len(text) and text[i].isspace():
            i += 1
        params: list[str] = []
        if i < len(text) and text[i] == "#":
            i += 1
            while i < len(text) and text[i].isspace():
                i += 1
            if i < len(text) and text[i] == "(":
                inner, i = _balanced(text, i)
                params = re.findall(r"\.(\w+)\s*\(", inner)
        while i < len(text) and text[i].isspace():
            i += 1
        ident = re.match(r"[A-Za-z_]\w*", text[i:])
        if not ident:
            continue
        i += ident.end()
        while i < len(text) and text[i].isspace():
            i += 1
        if i >= len(text) or text[i] != "(":
            continue
        inner, _ = _balanced(text, i)
        ports = re.findall(r"\.(\w+)\s*\(", inner)
        if ports:
            return params, ports
    return [], []


def _dut_stub(module: str, params: list[str], ports: list[str]) -> str:
    head = f"module {module}"
    if params:
        head += " #(" + ", ".join(f"parameter {p} = 0" for p in params) + ")"
    return head + " (" + ", ".join(f"input logic {p}" for p in ports) + ");\nendmodule\n"


def _load_defs(block_dir: Path) -> dict:
    repo = next((p for p in block_dir.parents if (p / "rtl").is_dir()), block_dir.parents[-1])
    ns = {"TB_DIR": block_dir, "SRC_DIR": repo / "rtl", "__file__": str(block_dir / "tb_defs.py")}
    src = (block_dir / "tb_defs.py").read_text(encoding="utf-8")
    exec(compile(src, str(block_dir / "tb_defs.py"), "exec"), ns)  # noqa: S102 - repo-owned defs
    return ns


def check(block_dir: Path) -> int:
    defs = _load_defs(block_dir)
    incdirs = [STUB]
    for key in ("PKG_INCDIRS", "TB_INCDIRS", "IF_INCDIRS"):
        for inc in defs.get(key, []):
            path = Path(inc)
            incdirs.append(path if path.is_absolute() else (block_dir / path).resolve())

    files = [STUB / "uvm_pkg.sv"]
    files += [block_dir / f for f in defs.get("IF_FILES", [])]
    files += [block_dir / f for f in defs.get("PKG_FILES", [])]

    tb_files = [block_dir / f for f in defs.get("TB_FILES", [])]
    top_name = defs.get("TOP_MODULE", "tb_top")
    tb_top = next((f for f in tb_files if f.name == f"{top_name}.sv"), None)
    files += [f for f in tb_files if f is not tb_top]

    if tb_top is not None:
        rtl = defs.get("RTL_FILES", [])
        module = Path(str(rtl[0])).stem if rtl else top_name
        params, ports = _instantiation(tb_top.read_text(encoding="utf-8", errors="replace"), module)
        if ports:
            scratch = WORK / block_dir.name
            scratch.mkdir(parents=True, exist_ok=True)
            stub = scratch / "dut_stub.sv"
            stub.write_text(_dut_stub(module, params, ports), encoding="utf-8")
            files.append(stub)
            files.append(tb_top)
        else:
            print(f"[{block_dir.name}] WARN: no named-port instantiation of {module}; tb_top skipped")

    bag = Bag()
    po = parsing.PreprocessorOptions()
    po.additionalIncludePaths = [str(p) for p in incdirs]
    raw = defs.get("TB_DEFINES", [])
    po.predefines = [f"{k}={v}" for k, v in raw.items()] if isinstance(raw, dict) else [str(x) for x in raw]
    bag.preprocessorOptions = po

    sm = pyslang.SourceManager()
    comp = ast.Compilation(bag)
    for path in files:
        comp.addSyntaxTree(syntax.SyntaxTree.fromFile(str(path), sm, bag))

    engine = DiagnosticEngine(sm)
    client = TextDiagnosticClient()
    engine.addClient(client)
    for diag in comp.getAllDiagnostics():
        code = str(diag.code)
        if "MissingTimeScale" in code:
            continue
        if diag.isError() or "VirtualArgNameMismatch" in code:
            engine.issue(diag)
    out = client.getString().strip()
    if out:
        print(f"[{block_dir.name}] DIAGNOSTICS\n{out}")
        return 1
    print(f"[{block_dir.name}] ok ({len(files)} units)")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    rc = 0
    for arg in sys.argv[1:]:
        rc |= check(Path(arg).resolve())
    sys.exit(rc)
