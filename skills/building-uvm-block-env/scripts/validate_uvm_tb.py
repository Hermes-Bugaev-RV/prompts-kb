#!/usr/bin/env python3
"""Dual-contour static validator for standalone QuestaSim 2021.1+ UVM 1.2 benches.

Runs completely inside temporary scratch space (preferring ~/work in Docker to
avoid /tmp noexec & size limits) and leaves zero artifacts in the target bench:

  [1/4] Zero-litter tree check & QuestaSim 2021.1 static invariants:
        - Canonical directory & core-file layout (interfaces, agents/*_agent,
          env, sequences/{*_base_seq,*_seq_lib}.svh, tests/{*_base_test,*_tests}.svh,
          pkg/*_pkg.sv, tb_top.sv; optional vsequencer, ref_model, ral)
        - Only .sv/.svh (and optional ref_model/*.cpp/*.h) allowed in --tb-dir
        - No Cyrillic in runtime string literals ("...")
        - No $root, program blocks, force, vendor dump tasks, or `uvm_field_*
        - Include guards (`ifndef / `define / `endif // MACRO) on all .svh files
        - Package header comment with vlog compilation order
        - No factory registration macro inside `virtual class`
        - Complete implementation of ancestor `pure virtual` methods
        - Questa `vsim-7033` multi-driver check (clocking output vs tb_top
          assign/always_* or DUT output/inout port connection)
        - Scoreboard / base_test empty-run (`SCB_EMPTY` / `expected_transactions`) guard
  [2/4] Full IEEE 1800-2017 & UVM 1.2 semantic compilation via `pyslang`
        (+ `g++ -std=c++17 -Wall -Wextra -Werror -fsyntax-only` and DPI-C symbol
        cross-check when `ref_model/` is present). Warnings QuestaSim rejects
        outright (`-Wvirtual-arg-name-mismatch` = vlog-2911) are promoted to
        errors via `PROMOTED_WARNINGS`, so they fail here instead of in `vlog`.
  [3/4] Style & UVM macro lint across ALL .sv and .svh files via
        `svsa --only verible` (`assets/tb.verible_lint`).
  [4/4] Hardware shell, SVA & DUT port-width lint via
        `svsa --only verilator --verilator-arg=--timing` (`assets/tb_shell.verilator_lint.vlt`)
        using temporary `dut_stub.sv` and AST-derived `tb_shell_check.sv`.

Exit codes:
  0 - All checks passed with zero errors and zero lint warnings
  1 - Validation or lint findings detected in the generated testbench
  2 - Configuration / CLI usage error
  3 - Underlying tool failure (missing pyslang/svsa/g++, tool crash/timeout)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    import pyslang
    from pyslang.parsing import PreprocessorOptions
    from pyslang.syntax import SyntaxKind, SyntaxTree
except ImportError as exc:
    print(
        f"[FATAL] pyslang is not installed ({exc}). Install with: pip install pyslang",
        file=sys.stderr,
    )
    sys.exit(3)


ALLOWED_ROOT_DIRS = {
    "interfaces",
    "agents",
    "env",
    "sequences",
    "tests",
    "pkg",
    "ref_model",
    "ral",
}
MANDATORY_ROOT_DIRS = (
    "interfaces",
    "agents",
    "env",
    "sequences",
    "tests",
    "pkg",
)
REQUIRED_AGENT_SUFFIXES = (
    "_seq_item.svh",
    "_cfg.svh",
    "_driver.svh",
    "_monitor.svh",
    "_sequencer.svh",
    "_agent.svh",
)
REQUIRED_ENV_SUFFIXES = (
    "_env_cfg.svh",
    "_predictor.svh",
    "_scoreboard.svh",
    "_coverage.svh",
    "_env.svh",
)
REQUIRED_SEQ_SUFFIXES = (
    "_base_seq.svh",
    "_seq_lib.svh",
)
REQUIRED_TEST_SUFFIXES = (
    "_base_test.svh",
    "_tests.svh",
)
FORBIDDEN_FILENAMES = {
    "makefile",
    "gnumakefile",
    "cmakelists.txt",
    "dodo.py",
    "tb_defs.py",
    "dut_stub.sv",
    "tb_shell_check.sv",
    "findings.json",
    "report.md",
    "sarif.json",
    "manifest.json",
}
FORBIDDEN_SUFFIXES = {
    ".do",
    ".tcl",
    ".sh",
    ".bash",
    ".bat",
    ".cmd",
    ".ps1",
    ".py",
    ".f",
    ".vlt",
    ".ucdb",
    ".vcd",
    ".wlf",
    ".log",
    ".o",
    ".so",
    ".dll",
    ".a",
}

CYRILLIC_RE = re.compile(r"[\u0400-\u04FF]")


@dataclass
class DutPort:
    name: str
    direction: str  # "input" | "output" | "inout"


@dataclass
class DutSpec:
    module_name: str
    stub_sv_text: str
    ports: dict[str, DutPort] = field(default_factory=dict)
    extra_pkg_names: set[str] = field(default_factory=set)


def _scratch_parent() -> str | None:
    """Prefer $UVM_TB_SCRATCH_DIR or ~/work (Docker sandbox) over /tmp."""
    env_dir = os.environ.get("UVM_TB_SCRATCH_DIR")
    if env_dir:
        p = Path(env_dir)
        if p.is_dir() and os.access(p, os.W_OK | os.X_OK):
            return str(p)
    home_work = Path.home() / "work"
    if home_work.is_dir() and os.access(home_work, os.W_OK | os.X_OK):
        return str(home_work)
    return None


def _rel(path: Path, base: Path) -> str:
    try:
        return path.resolve().relative_to(base.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def strip_comments_and_extract_strings(text: str) -> tuple[str, list[tuple[int, str]]]:
    """Strip // and /* */ comments; return (code_without_strings_or_comments, [(line, literal)]).

    Preserves newline counts in `code_only` so line numbers remain exact.
    """
    out_chars: list[str] = []
    strings: list[tuple[int, str]] = []
    i = 0
    n = len(text)
    line = 1

    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""

        if ch == "/" and nxt == "/":
            i += 2
            while i < n and text[i] != "\n":
                i += 1
            continue

        if ch == "/" and nxt == "*":
            i += 2
            while i < n:
                if text[i] == "\n":
                    out_chars.append("\n")
                    line += 1
                    i += 1
                elif text[i] == "*" and (i + 1 < n and text[i + 1] == "/"):
                    i += 2
                    out_chars.append(" ")
                    break
                else:
                    i += 1
            continue

        if ch == '"':
            prev = text[i - 1] if i > 0 else ""
            if prev == "`":
                out_chars.append(ch)
                i += 1
                continue
            start_line = line
            lit_chars: list[str] = []
            i += 1
            while i < n:
                c = text[i]
                if c == "\\" and i + 1 < n:
                    if text[i + 1] == "\n":
                        line += 1
                        out_chars.append("\n")
                    lit_chars.append(c)
                    lit_chars.append(text[i + 1])
                    i += 2
                    continue
                if c == '"' and (i == 0 or text[i - 1] != "`"):
                    i += 1
                    break
                if c == "\n":
                    line += 1
                    out_chars.append("\n")
                lit_chars.append(c)
                i += 1
            strings.append((start_line, "".join(lit_chars)))
            out_chars.append('""')
            continue

        if ch == "\n":
            line += 1
        out_chars.append(ch)
        i += 1

    return "".join(out_chars), strings


def _top_syntax_nodes(tree: Any) -> list[Any]:
    """Return top-level CST members regardless of whether root is CompilationUnit or single declaration."""
    if tree.root.kind == SyntaxKind.CompilationUnit:
        return list(tree.root.members)
    return [tree.root]


# =============================================================================
# Stage 0: Parse --dut-spec (.sv header/RTL or .json) -> DutSpec + dut_stub.sv
# =============================================================================


def build_dut_spec(spec_path: Path) -> DutSpec:
    if not spec_path.is_file():
        raise ValueError(f"DUT spec file not found: {spec_path}")

    suffix = spec_path.suffix.lower()
    if suffix == ".json":
        return _build_dut_spec_from_json(spec_path)
    if suffix in {".sv", ".v", ".svh", ".vh"}:
        return _build_dut_spec_from_sv(spec_path)
    raise ValueError(f"Unsupported --dut-spec format '{suffix}' (expected .sv/.v or .json)")


def _build_dut_spec_from_json(spec_path: Path) -> DutSpec:
    raw = json.loads(spec_path.read_text(encoding="utf-8"))
    mod_name = raw.get("module") or raw.get("module_name") or raw.get("name")
    if not mod_name:
        raise ValueError(f"{spec_path}: JSON spec must contain 'module' name")

    param_lines: list[str] = []
    for p in raw.get("parameters", []):
        if isinstance(p, str):
            decl = p.strip().rstrip(",")
            if not decl.startswith("parameter"):
                decl = f"parameter {decl}"
            param_lines.append(f"  {decl}")
        elif isinstance(p, dict):
            pname = p["name"]
            ptype = p.get("type", "int")
            pdef = p.get("default")
            if pdef is not None:
                param_lines.append(f"  parameter {ptype} {pname} = {pdef}".strip())
            else:
                param_lines.append(f"  parameter {ptype} {pname}".strip())

    port_lines: list[str] = []
    for pt in raw.get("ports", []):
        if isinstance(pt, str):
            port_lines.append(f"  {pt.strip().rstrip(',')}")
        elif isinstance(pt, dict):
            pdir = pt.get("dir") or pt.get("direction", "input")
            ptype = pt.get("type", "logic")
            pname = pt["name"]
            unpacked = pt.get("unpacked", "")
            suffix_dim = f" {unpacked}" if unpacked else ""
            port_lines.append(f"  {pdir} {ptype} {pname}{suffix_dim}")

    if not port_lines:
        raise ValueError(f"{spec_path}: JSON spec 'ports' list is empty")

    if param_lines:
        synth_sv = (
            f"`timescale 1ns/1ps\nmodule {mod_name} #(\n"
            + ",\n".join(param_lines)
            + "\n) (\n"
            + ",\n".join(port_lines)
            + "\n);\nendmodule\n"
        )
    else:
        synth_sv = (
            f"`timescale 1ns/1ps\nmodule {mod_name} (\n"
            + ",\n".join(port_lines)
            + "\n);\nendmodule\n"
        )

    return _parse_sv_text_to_dut_spec(synth_sv, str(spec_path))


def _build_dut_spec_from_sv(spec_path: Path) -> DutSpec:
    text = spec_path.read_text(encoding="utf-8", errors="replace")
    stripped, _ = strip_comments_and_extract_strings(text)
    if re.search(r"\bmodule\s+\w+", stripped) and not re.search(r"\bendmodule\b", stripped):
        text = text.rstrip() + "\nendmodule\n"
    return _parse_sv_text_to_dut_spec(text, str(spec_path))


def _parse_sv_text_to_dut_spec(sv_text: str, origin_label: str) -> DutSpec:
    sm = pyslang.SourceManager()
    tree = pyslang.syntax.SyntaxTree.fromText(sv_text, sm, origin_label)
    parse_errs = [d for d in tree.diagnostics if d.isError()]
    if parse_errs:
        msg = pyslang.DiagnosticEngine.reportAll(sm, parse_errs)
        raise ValueError(f"Failed to parse DUT spec ({origin_label}):\n{msg}")

    pkg_chunks: list[str] = []
    extra_pkg_names: set[str] = set()
    mod_decl = None

    for member in _top_syntax_nodes(tree):
        if member.kind == SyntaxKind.PackageDeclaration:
            pkg_chunks.append(str(member).strip())
            pkg_name = str(member.header.name).strip()
            if pkg_name:
                extra_pkg_names.add(pkg_name)
        elif member.kind == SyntaxKind.ModuleDeclaration:
            mod_decl = member

    if mod_decl is None:
        raise ValueError(f"No `module` declaration found in DUT spec: {origin_label}")

    mod_name = str(mod_decl.header.name).strip()
    header_text = str(mod_decl.header).strip()

    comp = pyslang.ast.Compilation()
    comp.addSyntaxTree(tree)
    ports: dict[str, DutPort] = {}
    out_assigns: list[str] = []

    target_inst = None
    for inst in comp.getRoot().topInstances:
        if inst.name == mod_name:
            target_inst = inst
            break
    if target_inst is None and comp.getRoot().topInstances:
        target_inst = comp.getRoot().topInstances[-1]

    if target_inst is not None:
        for sym in target_inst.body:
            if sym.kind == pyslang.ast.SymbolKind.Port:
                d_str = str(sym.direction)
                if d_str.endswith(".Out"):
                    pdir = "output"
                    out_assigns.append(f"  assign {sym.name} = '0;")
                elif d_str.endswith(".InOut"):
                    pdir = "inout"
                else:
                    pdir = "input"
                ports[sym.name] = DutPort(name=sym.name, direction=pdir)

    stub_lines = [
        "`timescale 1ns/1ps",
        "/* verilator lint_off UNDRIVEN */",
        "/* verilator lint_off UNUSEDSIGNAL */",
        "/* verilator lint_off UNUSEDPARAM */",
    ]
    for pkg in pkg_chunks:
        stub_lines.append(pkg)
        stub_lines.append("")
    stub_lines.append(header_text)
    stub_lines.extend(out_assigns)
    stub_lines.append(f"endmodule : {mod_name}")
    stub_lines.extend(
        [
            "/* verilator lint_on UNUSEDPARAM */",
            "/* verilator lint_on UNUSEDSIGNAL */",
            "/* verilator lint_on UNDRIVEN */",
            "",
        ]
    )
    return DutSpec(
        module_name=mod_name,
        stub_sv_text="\n".join(stub_lines),
        ports=ports,
        extra_pkg_names=extra_pkg_names,
    )


# =============================================================================
# Stage 1: Zero-Litter & QuestaSim 2021.1 Static Rules
# =============================================================================


def check_tree_and_questa_rules(tb_dir: Path, dut_spec: DutSpec) -> list[str]:
    errors: list[str] = []

    if not tb_dir.is_dir():
        return [f"[TREE] Directory does not exist: {tb_dir}"]

    all_files = sorted(p for p in tb_dir.rglob("*") if p.is_file())
    if not all_files:
        return [f"[TREE] Directory is empty: {tb_dir}"]

    sv_files: list[Path] = []
    svh_files: list[Path] = []
    cpp_files: list[Path] = []

    for f in all_files:
        rel = _rel(f, tb_dir)
        parts = Path(rel).parts
        lower_name = f.name.lower()
        suffix = f.suffix.lower()

        if any(part.startswith(".") for part in parts):
            errors.append(f"[TREE_LITTER] Hidden file not allowed in TB tree: {rel}")
            continue

        if lower_name in FORBIDDEN_FILENAMES or suffix in FORBIDDEN_SUFFIXES:
            errors.append(
                f"[TREE_LITTER] Forbidden build/script/report artifact '{rel}' "
                "(Zero-Build / Zero-Litter rule: only .sv/.svh and optional ref_model/*.cpp/*.h allowed)"
            )
            continue

        if len(parts) > 1 and parts[0] not in ALLOWED_ROOT_DIRS:
            errors.append(
                f"[TREE_LAYOUT] Unexpected top-level subdirectory '{parts[0]}' in {rel} "
                f"(allowed: {sorted(ALLOWED_ROOT_DIRS)})"
            )

        if suffix == ".sv":
            if "dut_stub" in lower_name or "tb_shell" in lower_name:
                errors.append(f"[TREE_LITTER] Temporary stub '{rel}' must not reside in TB tree")
            else:
                sv_files.append(f)
        elif suffix == ".svh":
            svh_files.append(f)
        elif suffix in {".cpp", ".cc", ".h", ".hpp"}:
            if parts[0] != "ref_model":
                errors.append(
                    f"[TREE_LAYOUT] C/C++ file '{rel}' must be placed inside ref_model/"
                )
            elif suffix in {".cpp", ".cc"}:
                cpp_files.append(f)
        else:
            errors.append(f"[TREE_LITTER] Disallowed file type '{rel}'")

    for req_dir in MANDATORY_ROOT_DIRS:
        if not (tb_dir / req_dir).is_dir():
            errors.append(f"[TREE_LAYOUT] Missing mandatory directory '{req_dir}/'")

    if_files = sorted((tb_dir / "interfaces").glob("*_if.sv")) if (tb_dir / "interfaces").is_dir() else []
    pkg_files = sorted((tb_dir / "pkg").glob("*_pkg.sv")) if (tb_dir / "pkg").is_dir() else []
    top_candidates = [p for p in sv_files if p.parent == tb_dir]

    if not if_files:
        errors.append("[TREE_LAYOUT] Missing interface file(s) under interfaces/*_if.sv")
    if not pkg_files:
        errors.append("[TREE_LAYOUT] Missing TB package under pkg/*_pkg.sv")
    if not (tb_dir / "tb_top.sv").is_file():
        errors.append("[TREE_LAYOUT] Missing top testbench module 'tb_top.sv' at root of TB dir")

    agents_dir = tb_dir / "agents"
    if agents_dir.is_dir():
        agent_subdirs = sorted(p for p in agents_dir.iterdir() if p.is_dir())
        if not agent_subdirs:
            errors.append("[TREE_LAYOUT] Missing agent directory under agents/<iface>_agent/")
        for adir in agent_subdirs:
            if not adir.name.endswith("_agent"):
                errors.append(
                    f"[TREE_LAYOUT] Agent directory '{_rel(adir, tb_dir)}' must end with '_agent'"
                )
                continue
            for sfx in REQUIRED_AGENT_SUFFIXES:
                if not any(adir.glob(f"*{sfx}")):
                    errors.append(
                        f"[TREE_LAYOUT] Missing '*{sfx}' inside {_rel(adir, tb_dir)}/"
                    )

    for folder_name, req_suffixes in (
        ("env", REQUIRED_ENV_SUFFIXES),
        ("sequences", REQUIRED_SEQ_SUFFIXES),
        ("tests", REQUIRED_TEST_SUFFIXES),
    ):
        fdir = tb_dir / folder_name
        if fdir.is_dir():
            for sfx in req_suffixes:
                if not any(fdir.glob(f"*{sfx}")):
                    errors.append(
                        f"[TREE_LAYOUT] Missing '*{sfx}' under {folder_name}/"
                    )

    for pf in pkg_files:
        ptext = pf.read_text(encoding="utf-8", errors="replace")
        if "vlog" not in ptext.lower():
            errors.append(
                f"[PKG_HEADER] {_rel(pf, tb_dir)}: missing comment header documenting exact Questa `vlog` compile order"
            )
        pcode, _ = strip_comments_and_extract_strings(ptext)
        if not re.search(r"\bimport\s+uvm_pkg\s*::\s*\*\s*;", pcode):
            errors.append(f"[PKG_SCOPE] {_rel(pf, tb_dir)}: missing `import uvm_pkg::*;` inside package")
        if "uvm_macros.svh" not in ptext:
            errors.append(f"[PKG_SCOPE] {_rel(pf, tb_dir)}: missing `` `include \"uvm_macros.svh\" ``")

    scb_empty_guard_seen = False
    extra_hdrs = sorted((tb_dir / "ref_model").glob("*.h*")) if (tb_dir / "ref_model").is_dir() else []
    for src in sv_files + svh_files + cpp_files + extra_hdrs:
        rel = _rel(src, tb_dir)
        raw = src.read_text(encoding="utf-8", errors="replace")
        code_only, literals = strip_comments_and_extract_strings(raw)

        for lineno, lit in literals:
            if CYRILLIC_RE.search(lit):
                preview = lit if len(lit) <= 60 else lit[:57] + "..."
                errors.append(
                    f"[CYRILLIC_STRING] {rel}:{lineno}: Cyrillic text in runtime string literal "
                    f'"{preview}" (breaks QuestaSim Windows transcript encoding; use English ASCII)'
                )
            if "SCB_EMPTY" in lit or "TEST_EMPTY_RUN" in lit:
                scb_empty_guard_seen = True

        if "expected_transactions" in code_only and ("SCB_EMPTY" in raw or "TEST_EMPTY_RUN" in raw):
            scb_empty_guard_seen = True

        if src.suffix.lower() in {".sv", ".svh"}:
            for idx, line in enumerate(code_only.splitlines(), 1):
                if re.search(r"\bprogram\s+(?:automatic\s+|static\s+)?\w+", line):
                    errors.append(f"[FORBIDDEN_PROGRAM] {rel}:{idx}: `program` blocks are forbidden in UVM TB")
                if re.search(r"\$root\b", line):
                    errors.append(f"[FORBIDDEN_ROOT] {rel}:{idx}: `$root` hierarchical references are forbidden")
                if re.search(r"`uvm_field_\w+", line):
                    errors.append(
                        f"[FORBIDDEN_UVM_FIELD] {rel}:{idx}: `uvm_field_*` macros are forbidden; "
                        "implement explicit do_copy/do_compare/convert2string"
                    )
                if re.search(r"\$(?:fsdbDump\w*|vcdplus\w*|shm_open)\b", line):
                    errors.append(
                        f"[FORBIDDEN_VENDOR] {rel}:{idx}: vendor-specific waveform task is not supported in QuestaSim"
                    )
                if re.search(r"\bforce\s+[\w.]", line):
                    errors.append(
                        f"[FORBIDDEN_FORCE] {rel}:{idx}: `force` is forbidden; use `reset_req` in interface for on-the-fly reset"
                    )

        if src.suffix.lower() == ".svh":
            m_ifndef = re.search(r"^\s*`ifndef\s+([A-Za-z_][A-Za-z0-9_]*)", code_only, re.M)
            m_define = re.search(r"^\s*`define\s+([A-Za-z_][A-Za-z0-9_]*)", code_only, re.M)
            endif_comments = re.findall(r"`endif\s*//\s*([A-Za-z_][A-Za-z0-9_]*)", raw)
            if not (m_ifndef and m_define):
                errors.append(f"[INCLUDE_GUARD] {rel}: missing `` `ifndef / `define `` include guard")
            elif m_ifndef.group(1) != m_define.group(1):
                errors.append(
                    f"[INCLUDE_GUARD] {rel}: mismatched guard macros ({m_ifndef.group(1)} vs {m_define.group(1)})"
                )
            elif not endif_comments or endif_comments[-1] != m_ifndef.group(1):
                errors.append(
                    f"[INCLUDE_GUARD] {rel}: closing `` `endif `` must carry matching comment `` `endif // {m_ifndef.group(1)} ``"
                )

        if src in if_files or src.name.endswith("_sva.sv"):
            if re.search(r"\bpackage\s+\w+", code_only):
                errors.append(f"[PKG_SCOPE] {rel}: interfaces and SVA modules must be outside `package`")

    if not scb_empty_guard_seen:
        errors.append(
            "[MISSING_SCB_EMPTY_GUARD] Scoreboard / base_test must guard against zero-transaction green runs "
            "(check `expected_transactions` / `checked_count` and raise `uvm_error(\"SCB_EMPTY\", ...)`)"
        )

    errors.extend(_check_classes_and_pure_virtual(sv_files + svh_files, tb_dir))
    errors.extend(_check_vsim_7033(if_files, top_candidates, dut_spec, tb_dir))
    return errors


_CLASS_HDR_RE = re.compile(
    r"\b(?P<virt>virtual\s+)?class\s+(?P<name>\w+)\s*(?:#\s*\([^;]*?\))?\s*"
    r"(?:extends\s+(?P<base>[\w:]+)\s*(?:#\s*\([^;]*?\))?)?\s*;",
    re.S,
)
_PURE_METH_RE = re.compile(
    r"\bpure\s+virtual\s+(?:function|task)\s+(?:automatic\s+|static\s+)?"
    r"(?:[\w:\[\]\s]+?\s+)?(?P<mname>\w+)\s*[\(;]"
)
_IMPL_METH_RE = re.compile(
    r"(?<!pure\s)\b(?:virtual\s+)?(?:function|task)\s+(?:automatic\s+|static\s+)?"
    r"(?:[\w:\[\]\s]+?\s+)?(?P<mname>\w+)\s*[\(;]"
)
_FACTORY_UTILS_RE = re.compile(
    r"`uvm_(?:component|object)(?:_param)?_utils(?:_begin)?\s*\(\s*(?P<cname>\w+)"
)


def _check_classes_and_pure_virtual(sources: list[Path], tb_dir: Path) -> list[str]:
    errors: list[str] = []
    classes: dict[str, dict[str, Any]] = {}

    for src in sources:
        rel = _rel(src, tb_dir)
        code, _ = strip_comments_and_extract_strings(src.read_text(encoding="utf-8", errors="replace"))
        for m in _CLASS_HDR_RE.finditer(code):
            cname = m.group("name")
            is_virtual = bool(m.group("virt"))
            base_raw = m.group("base") or ""
            base_name = base_raw.split("::")[-1] if base_raw else None

            end_idx = code.find("endclass", m.end())
            body = code[m.end() : end_idx if end_idx != -1 else len(code)]

            pure_set = {pm.group("mname") for pm in _PURE_METH_RE.finditer(body)}
            impl_set = {im.group("mname") for im in _IMPL_METH_RE.finditer(body)} - pure_set
            reg_names = {fm.group("cname") for fm in _FACTORY_UTILS_RE.finditer(body)}
            is_registered = (cname in reg_names) or bool(reg_names)

            if is_virtual and is_registered:
                errors.append(
                    f"[FACTORY_VIRTUAL_CLASS] {rel}: `virtual class {cname}` must NOT register in UVM factory "
                    "(`uvm_*_utils` instantiates an abstract class in QuestaSim)"
                )

            classes[cname] = {
                "file": rel,
                "virtual": is_virtual,
                "registered": is_registered,
                "base": base_name,
                "pure": pure_set,
                "impl": impl_set,
            }

    for cname, info in classes.items():
        if info["virtual"] or not info["registered"]:
            continue
        ancestors: list[str] = []
        cur = info["base"]
        guard = 0
        while cur and cur in classes and guard < 16:
            ancestors.append(cur)
            cur = classes[cur]["base"]
            guard += 1

        required_pure: set[str] = set()
        for anc in ancestors:
            required_pure |= classes[anc]["pure"]

        provided_impl: set[str] = set(info["impl"])
        for anc in ancestors:
            provided_impl |= classes[anc]["impl"]

        missing = sorted(required_pure - provided_impl)
        if missing:
            errors.append(
                f"[PURE_VIRTUAL_MISSING] {info['file']}: factory-registered class `{cname}` "
                f"is missing pure virtual method(s): {', '.join(missing)}"
            )

    return errors


def _check_vsim_7033(
    if_files: list[Path],
    top_files: list[Path],
    dut_spec: DutSpec,
    tb_dir: Path,
) -> list[str]:
    """Detect Questa vsim-7033 clashes."""
    errors: list[str] = []
    if_cb_outputs: dict[str, set[str]] = {}

    for iff in if_files:
        code, _ = strip_comments_and_extract_strings(iff.read_text(encoding="utf-8", errors="replace"))
        m_if = re.search(r"\binterface\s+(\w+)", code)
        if not m_if:
            continue
        if_type = m_if.group(1)

        wire_nets: set[str] = set()
        for wm in re.finditer(r"\b(?:wire|tri)\b[^;]*?\b(\w+)\s*(?:\[[^;]*\])?\s*;", code):
            wire_nets.add(wm.group(1))

        cb_outs: set[str] = set()
        for cb_body in re.findall(r"\bclocking\s+\w+\s*@[^;]*;(.*?)\bendclocking\b", code, re.S):
            for line in cb_body.splitlines():
                s = line.strip()
                if s.startswith("default "):
                    continue
                m_dir = re.match(r"^(?:output|inout)\s+(?:#\S+\s+)?(.+);$", s)
                if m_dir:
                    raw_names = m_dir.group(1)
                    for tok in raw_names.split(","):
                        sig = tok.strip().split("[")[0].strip().split()[-1]
                        if sig and sig not in wire_nets:
                            cb_outs.add(sig)
        if cb_outs:
            if_cb_outputs[if_type] = cb_outs

    if not if_cb_outputs:
        return errors

    sm = pyslang.SourceManager()
    for tf in top_files:
        rel = _rel(tf, tb_dir)
        text = tf.read_text(encoding="utf-8", errors="replace")
        code, _ = strip_comments_and_extract_strings(text)
        tree = pyslang.syntax.SyntaxTree.fromText(text, sm, rel)

        inst_to_if: dict[str, str] = {}
        for mod in _top_syntax_nodes(tree):
            if mod.kind != SyntaxKind.ModuleDeclaration:
                continue
            for bm in mod.members:
                if bm.kind == SyntaxKind.HierarchyInstantiation:
                    tname = str(bm.type).strip()
                    if tname in if_cb_outputs:
                        for hinst in bm.instances:
                            iname = str(hinst.decl.name).strip()
                            inst_to_if[iname] = tname

        if not inst_to_if:
            continue

        for lineno, line in enumerate(code.splitlines(), 1):
            for m_drv in re.finditer(
                r"\b(?:assign|always_comb|always_ff)\b[^;]*?\b(\w+)\.(\w+)\s*(?:\[[^\]]*\])?\s*<=?",
                line,
            ):
                iname, sname = m_drv.group(1), m_drv.group(2)
                if_type = inst_to_if.get(iname)
                if if_type and sname in if_cb_outputs.get(if_type, set()):
                    errors.append(
                        f"[VSIM_7033] {rel}:{lineno}: `{iname}.{sname}` is driven in `{rel}` "
                        f"while `{if_type}` declares `{sname}` as a clocking-block `output`/`inout` "
                        "(QuestaSim fails elaboration with vsim-7033)"
                    )
            m_plain = re.match(r"^\s*(\w+)\.(\w+)\s*(?:\[[^\]]*\])?\s*(?:=|<=)", line)
            if m_plain:
                iname, sname = m_plain.group(1), m_plain.group(2)
                if_type = inst_to_if.get(iname)
                if if_type and sname in if_cb_outputs.get(if_type, set()):
                    errors.append(
                        f"[VSIM_7033] {rel}:{lineno}: `{iname}.{sname}` is procedurally/combinatorially driven "
                        f"in `{rel}` while `{if_type}` declares `{sname}` as a clocking-block `output`/`inout`"
                    )

        for mod in _top_syntax_nodes(tree):
            if mod.kind != SyntaxKind.ModuleDeclaration:
                continue
            for bm in mod.members:
                if bm.kind != SyntaxKind.HierarchyInstantiation:
                    continue
                tname = str(bm.type).strip()
                if tname != dut_spec.module_name:
                    continue
                for hinst in bm.instances:
                    for conn in hinst.connections:
                        if conn.kind == SyntaxKind.NamedPortConnection:
                            pname = str(conn.name).strip()
                            pinfo = dut_spec.ports.get(pname)
                            if not pinfo or pinfo.direction not in {"output", "inout"}:
                                continue
                            expr_str = str(conn.expr).strip() if conn.expr is not None else ""
                            for m_ref in re.finditer(r"\b(\w+)\.(\w+)\b", expr_str):
                                iname, sname = m_ref.group(1), m_ref.group(2)
                                if_type = inst_to_if.get(iname)
                                if if_type and sname in if_cb_outputs.get(if_type, set()):
                                    errors.append(
                                        f"[VSIM_7033] {rel}: DUT {pinfo.direction} port `.{pname}({iname}.{sname})` "
                                        f"drives `{iname}.{sname}`, which `{if_type}` also declares as a "
                                        "clocking-block `output`/`inout` (causes vsim-7033 at elaboration)"
                                    )

    return errors


# =============================================================================
# Stage 2: Full Compilation with pyslang + Optional C++17 DPI-C Check
# =============================================================================


# pyslang raises these as warnings; QuestaSim `vlog` rejects them as hard errors, so a
# bench that is clean here would still fail its first licensed compile run.
PROMOTED_WARNINGS: dict[str, str] = {
    # Argument name of an overriding virtual method differs from the base class
    # (uvm_subscriber::write(T t); phase methods take `phase`) — vlog-2911.
    "VirtualArgNameMismatch": "vlog-2911",
}


def _promoted_warning_code(diag: Any) -> str | None:
    """QuestaSim error code for a pyslang warning that vlog treats as a hard error."""
    if diag.isError():
        return None
    code_name = str(diag.code)
    for diag_name, vlog_code in PROMOTED_WARNINGS.items():
        if diag_name in code_name:
            return vlog_code
    return None


def _append_pyslang_report(errors: list[str], sm: Any, diags: list[Any], label: str) -> None:
    """Render selected diagnostics into `errors`, keeping note lines under the same label."""
    if not diags:
        return
    rendered = pyslang.DiagnosticEngine.reportAll(sm, diags).strip()
    for block in rendered.splitlines():
        errors.append(f"{label} {block}")


def run_pyslang_and_dpi_check(
    tb_dir: Path,
    assets_dir: Path,
    scratch: Path,
    dut_spec: DutSpec,
    cxx_bin: str,
) -> list[str]:
    errors: list[str] = []

    uvm_inc = scratch / "uvm_inc"
    uvm_inc.mkdir(parents=True, exist_ok=True)
    (uvm_inc / "uvm_macros.svh").write_text(
        "`ifndef UVM_MACROS_SVH\n"
        "`define UVM_MACROS_SVH\n"
        "`define UVM_MACROS_ONLY\n"
        '`include "uvm_pkg_stub.sv"\n'
        "`undef UVM_MACROS_ONLY\n"
        "`endif // UVM_MACROS_SVH\n",
        encoding="utf-8",
    )

    dut_stub_path = scratch / "dut_stub.sv"
    dut_stub_path.write_text(dut_spec.stub_sv_text, encoding="utf-8")

    inc_dirs: list[Path] = [uvm_inc, assets_dir, tb_dir]
    for sub in sorted(p for p in tb_dir.rglob("*") if p.is_dir()):
        inc_dirs.append(sub)

    if_dir = tb_dir / "interfaces"
    if_units = sorted(if_dir.glob("*.sv")) if if_dir.is_dir() else []
    pkg_dir = tb_dir / "pkg"
    pkg_units = sorted(pkg_dir.glob("*.sv")) if pkg_dir.is_dir() else []
    top_units = sorted(p for p in tb_dir.glob("*.sv") if p.is_file())
    other_sv = sorted(
        p
        for p in tb_dir.rglob("*.sv")
        if p not in set(if_units) | set(pkg_units) | set(top_units)
    )

    compile_order: list[Path] = [
        assets_dir / "uvm_pkg_stub.sv",
        dut_stub_path,
        *if_units,
        *other_sv,
        *pkg_units,
        *top_units,
    ]

    sm = pyslang.SourceManager()
    bag = pyslang.Bag()
    pp = PreprocessorOptions()
    pp.additionalIncludePaths = [str(d) for d in inc_dirs]
    bag.preprocessorOptions = pp

    comp = pyslang.ast.Compilation(bag)
    for unit in compile_order:
        tree = SyntaxTree.fromFile(str(unit), sm, bag)
        comp.addSyntaxTree(tree)

    all_diags = comp.getAllDiagnostics()
    err_diags = [d for d in all_diags if d.isError()]
    _append_pyslang_report(errors, sm, err_diags, "[PYSLANG]")

    # Warnings pyslang only warns about but QuestaSim refuses to compile: report
    # them as errors of their own, otherwise the bench passes here and dies in vlog.
    promoted: dict[str, list[Any]] = {}
    for diag in all_diags:
        vlog_code = _promoted_warning_code(diag)
        if vlog_code:
            promoted.setdefault(vlog_code, []).append(diag)
    for vlog_code in sorted(promoted):
        label = "[" + vlog_code.upper().replace("-", "_") + "]"
        _append_pyslang_report(errors, sm, promoted[vlog_code], label)

    ref_dir = tb_dir / "ref_model"
    if ref_dir.is_dir():
        cpp_sources = sorted(list(ref_dir.glob("*.cpp")) + list(ref_dir.glob("*.cc")))
        hdr_sources = sorted(list(ref_dir.glob("*.h")) + list(ref_dir.glob("*.hpp")))
        if not cpp_sources:
            errors.append("[DPI_C] ref_model/ exists but contains no .cpp/.cc source files")
        else:
            errors.extend(_validate_dpi_cpp(tb_dir, ref_dir, cpp_sources, hdr_sources, cxx_bin))

    return errors


def _validate_dpi_cpp(
    tb_dir: Path,
    ref_dir: Path,
    cpp_sources: list[Path],
    hdr_sources: list[Path],
    cxx_bin: str,
) -> list[str]:
    errors: list[str] = []

    if not shutil.which(cxx_bin):
        print(f"[FATAL] C++ compiler '{cxx_bin}' not found in PATH", file=sys.stderr)
        sys.exit(3)

    combined_cpp = ""
    for f in cpp_sources + hdr_sources:
        txt = f.read_text(encoding="utf-8", errors="replace")
        combined_cpp += "\n" + txt
        if re.search(r'#\s*include\s*[<"](?:Python\.h|pybind11)', txt):
            errors.append(
                f"[DPI_C] {_rel(f, tb_dir)}: Python/pybind11 headers are forbidden in DPI-C models (use pure C++17 stdlib)"
            )

    if 'extern "C"' not in combined_cpp:
        errors.append('[DPI_C] ref_model/ must expose C-ABI entry points via `extern "C"`')

    sv_dpi_funcs: set[str] = set()
    for svf in list(tb_dir.rglob("*.sv")) + list(tb_dir.rglob("*.svh")):
        raw_sv = svf.read_text(encoding="utf-8", errors="replace")
        no_comments = re.sub(r"//[^\n]*|/\*.*?\*/", " ", raw_sv, flags=re.S)
        for m in re.finditer(
            r'\bimport\s+"DPI-C"\s+(?:context\s+|pure\s+)?(?:(\w+)\s*=\s*)?(?:function|task)\s+[^;(]+?\b(\w+)\s*\(',
            no_comments,
        ):
            c_sym = m.group(1) or m.group(2)
            sv_dpi_funcs.add(c_sym)

    if not sv_dpi_funcs:
        errors.append('[DPI_C] ref_model/ is present, but no `import "DPI-C"` declarations found in SV files')
    else:
        cpp_stripped, _ = strip_comments_and_extract_strings(combined_cpp)
        for c_sym in sorted(sv_dpi_funcs):
            if not re.search(rf"\b{re.escape(c_sym)}\s*\(", cpp_stripped):
                errors.append(
                    f"[DPI_C] Symbol `{c_sym}` imported via DPI-C in SV was not found in ref_model/"
                )

    for cpp in cpp_sources:
        cmd = [
            cxx_bin,
            "-std=c++17",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-fsyntax-only",
            f"-I{ref_dir}",
            str(cpp),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if res.returncode != 0:
            out = (res.stdout + "\n" + res.stderr).strip()
            errors.append(f"[DPI_CPP_COMPILE] {_rel(cpp, tb_dir)} failed g++ syntax/type check:\n{out}")

    return errors


# =============================================================================
# Stage 3 & 4: Separate `svsa` Contours (Verible on all .sv/.svh + Verilator shell)
# =============================================================================


def build_tb_shell_check_sv(tb_dir: Path, dut_spec: DutSpec) -> str:
    """Transform `tb_top.sv` into `tb_shell_check.sv` using pyslang CST."""
    top_candidates = sorted(p for p in tb_dir.glob("*.sv") if p.is_file())
    if not top_candidates:
        raise ValueError(f"No top-level .sv file found in {tb_dir}")
    top_file = top_candidates[0]
    raw_text = top_file.read_text(encoding="utf-8", errors="replace")

    tb_pkg_names: set[str] = {"uvm_pkg"}
    pkg_dir = tb_dir / "pkg"
    if pkg_dir.is_dir():
        for pf in pkg_dir.glob("*.sv"):
            code, _ = strip_comments_and_extract_strings(pf.read_text(encoding="utf-8", errors="replace"))
            for pm in re.finditer(r"\bpackage\s+(\w+)\s*;", code):
                tb_pkg_names.add(pm.group(1))

    cleaned_lines: list[str] = []
    for line in raw_text.splitlines():
        if re.match(r'^\s*`include\s+"uvm_macros\.svh"', line):
            continue
        cleaned_lines.append(line)
    pre_text = "\n".join(cleaned_lines) + "\n"

    sm = pyslang.SourceManager()
    tree = pyslang.syntax.SyntaxTree.fromText(pre_text, sm, top_file.name)

    out_chunks: list[str] = [
        "`timescale 1ns/1ps",
        "// Auto-generated hardware shell from tb_top.sv for semantic check",
    ]

    found_mod = False
    for member in _top_syntax_nodes(tree):
        if member.kind == SyntaxKind.PackageImportDeclaration:
            imp_text = str(member).strip()
            if any(re.search(rf"\b{re.escape(pkg)}\s*::", imp_text) for pkg in tb_pkg_names):
                continue
            out_chunks.append(imp_text)
        elif member.kind == SyntaxKind.ModuleDeclaration:
            found_mod = True
            orig_hdr = str(member.header).strip()
            orig_name = str(member.header.name).strip()
            renamed_hdr = re.sub(
                rf"\bmodule\s+(?:automatic\s+|static\s+)?{re.escape(orig_name)}\b",
                "module tb_shell_check",
                orig_hdr,
                count=1,
            )
            out_chunks.append(renamed_hdr)

            for bm in member.members:
                bm_str = str(bm)
                if bm.kind in {SyntaxKind.InitialBlock, SyntaxKind.FinalBlock}:
                    if re.search(
                        r"\b(?:uvm_config_db|run_test|uvm_top|uvm_coreservice|\$dumpfile|\$dumpvars)\b",
                        bm_str,
                    ):
                        kept_hw = _extract_pure_hw_initial_lines(bm_str)
                        if kept_hw:
                            out_chunks.append(kept_hw)
                        continue
                if bm.kind == SyntaxKind.BindDirective:
                    bm_str = re.sub(
                        rf"\bbind\s+{re.escape(orig_name)}\b",
                        "bind tb_shell_check",
                        bm_str,
                    )
                out_chunks.append(bm_str.rstrip())

            out_chunks.append("endmodule : tb_shell_check")
        else:
            m_str = str(member).strip()
            if m_str and "uvm_" not in m_str:
                out_chunks.append(m_str)

    if not found_mod:
        raise ValueError(f"No `module` found inside {top_file.name}")

    return "\n\n".join(out_chunks) + "\n"


def _extract_pure_hw_initial_lines(block_text: str) -> str:
    hw_lines: list[str] = []
    for line in block_text.splitlines():
        s = line.strip()
        if not s or s.startswith("//"):
            continue
        if re.match(r"^initial\b", s) or s in {"begin", "end"} or s.startswith("end :"):
            continue
        if re.search(r"\b(?:uvm_|run_test|\$dump|\$timeformat|\$finish)", s):
            continue
        hw_lines.append("    " + s)
    if not hw_lines:
        return ""
    return "  initial begin\n" + "\n".join(hw_lines) + "\n  end"


def _parse_svsa_findings(outdir: Path, label: str) -> list[str]:
    findings_files = sorted(outdir.rglob("findings.json"))
    formatted: list[str] = []
    for ff in findings_files:
        try:
            items = json.loads(ff.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        for it in items:
            f_path = it.get("file", "<unknown>")
            line = it.get("line", 0)
            col = it.get("column")
            loc = f"{f_path}:{line}:{col}" if col else f"{f_path}:{line}"
            sev = it.get("severity", "warning").upper()
            rule = it.get("rule", "lint")
            msg = it.get("message", "")
            ctx = it.get("context")
            ctx_sfx = f" (context: {ctx})" if ctx else ""
            formatted.append(f"[{label}] {loc}: {sev} [{rule}] {msg}{ctx_sfx}")
    return formatted


def run_svsa_verible(
    tb_dir: Path,
    assets_dir: Path,
    scratch: Path,
    svsa_bin: str,
) -> list[str]:
    all_tb_files = sorted(
        list(tb_dir.rglob("*.sv")) + list(tb_dir.rglob("*.svh")),
        key=lambda p: _rel(p, tb_dir),
    )
    tb_all_f = scratch / "tb_all.f"
    tb_all_f.write_text(
        "\n".join(p.resolve().as_posix() for p in all_tb_files) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    outdir = scratch / "svsa_verible"
    cmd = [
        svsa_bin,
        "-f",
        str(tb_all_f),
        "--only",
        "verible",
        "--verible-rules",
        str(assets_dir / "tb.verible_lint"),
        "--fail-on",
        "warning",
        "--format",
        "json,md",
        "--outdir",
        str(outdir),
        "-q",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode == 0:
        return []
    if res.returncode == 1:
        parsed = _parse_svsa_findings(outdir, "SVSA-VERIBLE")
        if parsed:
            return parsed
        return [f"[SVSA-VERIBLE] Lint findings reported (exit 1): {res.stdout} {res.stderr}".strip()]

    logs = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in outdir.rglob("verible.log"))
    print(
        f"[FATAL] svsa (verible) failed with exit code {res.returncode}:\n{res.stderr}\n{logs}",
        file=sys.stderr,
    )
    sys.exit(res.returncode if res.returncode in {2, 3} else 3)


def run_svsa_verilator(
    tb_dir: Path,
    assets_dir: Path,
    scratch: Path,
    dut_spec: DutSpec,
    svsa_bin: str,
) -> list[str]:
    dut_stub_path = scratch / "dut_stub.sv"
    if not dut_stub_path.is_file():
        dut_stub_path.write_text(dut_spec.stub_sv_text, encoding="utf-8")

    shell_sv_text = build_tb_shell_check_sv(tb_dir, dut_spec)
    shell_path = scratch / "tb_shell_check.sv"
    shell_path.write_text(shell_sv_text, encoding="utf-8", newline="\n")

    if_dir = tb_dir / "interfaces"
    if_files = sorted(if_dir.glob("*_if.sv")) if if_dir.is_dir() else []
    sva_files = sorted(if_dir.glob("*_sva.sv")) if if_dir.is_dir() else []
    other_if = (
        sorted(p for p in if_dir.glob("*.sv") if p not in set(if_files) | set(sva_files))
        if if_dir.is_dir()
        else []
    )

    shell_sources = [
        dut_stub_path,
        *if_files,
        *sva_files,
        *other_if,
        shell_path,
    ]
    tb_shell_f = scratch / "tb_shell.f"
    tb_shell_f.write_text(
        "\n".join(p.resolve().as_posix() for p in shell_sources) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    outdir = scratch / "svsa_verilator"
    cmd = [
        svsa_bin,
        "-f",
        str(tb_shell_f),
        "-I",
        str(tb_dir.resolve()),
        "--only",
        "verilator",
        "--top",
        "tb_shell_check",
        "--verilator-config",
        str(assets_dir / "tb_shell.verilator_lint.vlt"),
        "--verilator-arg=--timing",
        "--fail-on",
        "warning",
        "--format",
        "json,md",
        "--outdir",
        str(outdir),
        "-q",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode == 0:
        return []
    if res.returncode == 1:
        parsed = _parse_svsa_findings(outdir, "SVSA-VERILATOR")
        if parsed:
            return parsed
        return [f"[SVSA-VERILATOR] Lint findings reported (exit 1): {res.stdout} {res.stderr}".strip()]

    logs = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in outdir.rglob("verilator.log"))
    if res.returncode == 3 and "%Error" in logs:
        err_lines = [
            f"[SVSA-VERILATOR] {ln.strip()}"
            for ln in logs.splitlines()
            if ln.lstrip().startswith(("%Error", "%Warning"))
        ]
        if err_lines:
            return err_lines

    print(
        f"[FATAL] svsa (verilator) failed with exit code {res.returncode}:\n{res.stderr}\n{logs}",
        file=sys.stderr,
    )
    sys.exit(res.returncode if res.returncode in {2, 3} else 3)


# =============================================================================
# CLI Entrypoint
# =============================================================================


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="Validate a standalone QuestaSim 2021.1+ UVM 1.2 block testbench (pyslang + svsa)."
    )
    ap.add_argument(
        "--tb-dir",
        required=True,
        help="Path to generated <dut>_uvm_tb directory",
    )
    ap.add_argument(
        "--dut-spec",
        required=True,
        help="Path to external DUT module header (.sv/.v) or port specification (.json)",
    )
    ap.add_argument(
        "--svsa-bin",
        default=os.environ.get("SVSA_BIN", "svsa"),
        help="Path or command name for svsa CLI (default: svsa)",
    )
    ap.add_argument(
        "--cxx",
        default=os.environ.get("CXX", "g++"),
        help="C++17 compiler for optional ref_model/ DPI-C check (default: g++)",
    )
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    script_dir = Path(__file__).resolve().parent
    assets_dir = script_dir.parent / "assets"

    for req_asset in ("uvm_pkg_stub.sv", "tb.verible_lint", "tb_shell.verilator_lint.vlt"):
        if not (assets_dir / req_asset).is_file():
            print(f"[FATAL] Missing skill asset: {assets_dir / req_asset}", file=sys.stderr)
            return 2

    svsa_resolved = shutil.which(args.svsa_bin) or (
        args.svsa_bin if Path(args.svsa_bin).is_file() else None
    )
    if not svsa_resolved:
        print(f"[FATAL] svsa binary not found: '{args.svsa_bin}'", file=sys.stderr)
        return 3

    tb_dir = Path(args.tb_dir).resolve()
    spec_path = Path(args.dut_spec).resolve()

    try:
        dut_spec = build_dut_spec(spec_path)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"[CONFIG_ERROR] {exc}", file=sys.stderr)
        return 2

    before_files = {p.resolve() for p in tb_dir.rglob("*")} if tb_dir.is_dir() else set()

    all_findings: list[str] = []
    scratch_parent = _scratch_parent()

    with tempfile.TemporaryDirectory(prefix="uvm_tb_validate_", dir=scratch_parent) as tmp_str:
        scratch = Path(tmp_str)

        f_stage1 = check_tree_and_questa_rules(tb_dir, dut_spec)
        print(
            f"[1/4] QuestaSim 2021.1 & Zero-Litter rules : "
            f"{'PASS' if not f_stage1 else f'FAIL ({len(f_stage1)} issue(s))'}"
        )
        all_findings.extend(f_stage1)

        if tb_dir.is_dir():
            f_stage2 = run_pyslang_and_dpi_check(tb_dir, assets_dir, scratch, dut_spec, args.cxx)
            print(
                f"[2/4] pyslang IEEE 1800 / UVM 1.2 (+DPI)   : "
                f"{'PASS' if not f_stage2 else f'FAIL ({len(f_stage2)} issue(s))'}"
            )
            all_findings.extend(f_stage2)

            f_stage3 = run_svsa_verible(tb_dir, assets_dir, scratch, svsa_resolved)
            print(
                f"[3/4] svsa (Verible .sv + .svh UVM lint)   : "
                f"{'PASS' if not f_stage3 else f'FAIL ({len(f_stage3)} issue(s))'}"
            )
            all_findings.extend(f_stage3)

            try:
                f_stage4 = run_svsa_verilator(tb_dir, assets_dir, scratch, dut_spec, svsa_resolved)
            except ValueError as exc:
                f_stage4 = [f"[TB_SHELL_ERROR] {exc}"]
            print(
                f"[4/4] svsa (Verilator shell + SVA + widths): "
                f"{'PASS' if not f_stage4 else f'FAIL ({len(f_stage4)} issue(s))'}"
            )
            all_findings.extend(f_stage4)

    after_files = {p.resolve() for p in tb_dir.rglob("*")} if tb_dir.is_dir() else set()
    leaked = sorted(after_files - before_files)
    if leaked:
        for lf in leaked:
            all_findings.append(f"[SCRATCH_LEAK] Validator leaked file into TB tree: {lf}")

    if all_findings:
        print(f"\nVALIDATION FAILED — {len(all_findings)} total issue(s):")
        for item in all_findings:
            print(f"  - {item}")
        return 1

    print(
        f"\nVALIDATION PASSED — {tb_dir.name} (DUT `{dut_spec.module_name}`) is clean across both contours."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
