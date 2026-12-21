# Renaming bench test classes to plan IDs

The plan says `TC-POS-01`, the class says `board_reset_test_startup`, and `doit scan` shows a third spelling of the same test. This user wants one contract: **`TC-XXX-NN` → `<dut>_test_tc_xxx_nn`**, file name equal to the class name, guard macro the class name in upper case. The rename is mechanical, but four things bite: git history, occurrence counts, prefix collisions, and mirrors outside `tests/`.

## Target mapping

| Plan | Class | File | Guard |
| :--- | :--- | :--- | :--- |
| `TC-CRN-01` | `board_reset_test_tc_crn_01` | `board_reset_test_tc_crn_01.svh` | `BOARD_RESET_TEST_TC_CRN_01_SV` |

One plan ID = one executed test. A plan entry carrying «вариант A / вариант B» where the variants need separate simulation runs is split into two IDs: keep the surviving ID on variant A and **append** a new one (`TC-CRN-03`) — never renumber, because reports, covergroups and the bench history trace by ID.

## Steps

1. **`git mv` the whole set in one shell call**, then commit the shape on its own so `git log --follow` survives and the rename diff is readable.
2. **Rewrite the class name with a guarded script, not by hand.** Per file: replace the lower-case class name, assert the expected occurrence count, then replace the upper-case guard macro and assert again; abort the whole run on any mismatch. Expected counts in a per-test `.svh`:
   - lower case: **5** — header comment, `class … extends`, `` `uvm_component_utils ``, `new(string name = "…")`, `endclass : …`; **6** when the header names the class twice (the `+UVM_TESTNAME=…` mention);
   - upper case: **3** — `` `ifndef ``, `` `define ``, `` `endif // … ``.
   A count that differs means the file has a mention you have not accounted for — investigate instead of loosening the assert.
3. **Order the pairs longest-name-first.** `board_reset_test_startup` is a prefix of `board_reset_test_startup_request_b`, so replacing the shorter name first rewrites its sibling into a class that does not exist; the script still exits cleanly and the error surfaces only at compile. Do `_startup_overlap` and `_startup_request_b` before `_startup`.
4. **Fix every mirror before running anything:** the tests package's `` `include `` list plus its “which TCs live here” comment, `tb_top.sv`'s `run_test("…")`, `DEFAULT_TEST` **and** the run examples in `tb_defs.py`'s docstring, and the `+UVM_TESTNAME=…` line in the compile-order comment of `pkg/<dut>_pkg.sv`. Grep the whole repo for the old names afterwards — a docstring or comment elsewhere keeps the stale spelling alive for the next session.
5. **Verify through the runner, then statically** (no simulator needed):
   ```bash
   doit scan -b <block>                    # N tests, new names, no DEFAULT_TEST warning
   doit regress -b <block> --dry-run       # same N
   TB_DIR=<block> doit -f <runner> env     # include-зависимости count unchanged
   python3 <repo>/scripts/questa_contract_check.py <block>   # 0 problems
   ```
   Then pyslang `Compilation` over stub UVM + interface + `pkg` + `pkg_test` + `tb_top` + a DUT stub (expect 0 real errors, `MissingTimeScale` filtered) with a one-file negative control (an extra argument to a helper must yield `DiagCode(TooManyArguments)`), and Verible with the TB profile in a flat scratch dir.

## Pitfalls

- **A rename that only touches `tests/` leaves `DEFAULT_TEST` pointing at a class that no longer exists.** `doit scan` then warns and `doit sim -b <block>` fails at `run_test`, which reads as a missing test rather than a stale config.
- **The `run_test("…")` default in `tb_top` and `DEFAULT_TEST` in `tb_defs.py` are two owners of one fact.** Rename both in the same commit; the runner passes `+UVM_TESTNAME`, so a mismatch only shows up when the simulator is invoked without a `-t`.
- **After the rename, the doc must carry the new IDs too.** Adding a `TC-RND-01` for a previously undocumented test means a §5 entry, a «Проверка» line, and a header sentence stating the class-name convention — otherwise the mapping exists only in the code.
