# Splitting Interfaces for Agent Reuse (VIP boundaries)

Use when a bench has several agents and the question is: *can this agent be lifted into another block?* Answer it at the interface level, not the class level.

## 1. Find the contract levels first

A DUT boundary is not one bus. Map every bench signal to the contract it belongs to, then check which contracts are actually exposed on the DUT ports:

| Contract level | Typical signals | Who is the peer |
| :--- | :--- | :---|
| **Device command side** | start/enable, opcode, address, payload, status flags | the test / a register-side agent |
| **Byte-transfer handshake** | `start`, `tx_data`, `done`, `rx_data`, `cs_n` | a transfer engine (often an instantiated module, not a top-level port) |
| **Physical bus** | clock/enable strobe, `sck`, `mosi`, `miso`, chip select | a real peripheral or a bit-level BFM |

An agent can be reused only against a DUT that exposes the *same* level. A peer that answers the byte-transfer handshake cannot be swapped for a bit-level peripheral: the bit-level signals are not DUT ports, there is nothing to connect them to.

**How to verify the level** — trace the composition instead of reading names:
```bash
grep -rn '<transfer_module>' rtl/src          # who instantiates it
sed -n '1,60p' rtl/src/<top_module>.v          # which signals are real top-level ports
```
Handshake signals that appear as `wire` inside a top module are internal; the external bus is that module's port list.

## 2. Boundary rules that make an agent liftable

1. **One interface per contract.** Each contract gets its own `*_if.sv` with modports for each direction (`req_mp`/`rsp_mp`, `mst_mp`/`slv_mp`) and one input-only `mon_mp`.
2. **Interface named by protocol, not by DUT.** Otherwise every holder inherits one device's port list.
3. **Drivers hold modports.** Verify with `grep -rn 'virtual <iface>_if' agents/`; a driver with the unmodported interface has no compile-time direction guard.
4. **No agent reads another protocol's signals.** Every cross-protocol observation must arrive through an analysis-port event. Audit with:
   ```bash
   grep -o 'vif\.[a-z_]*' agents/<a>_agent/*.svh | sort -u
   grep -o 'mon_vif\.[a-z_]*' agents/<a>_agent/*monitor.svh | sort -u
   ```
   Anything in that list that is not in the agent's own contract is a coupling that has to be converted to an event.
5. **Response model lives inside the agent.** The peer's device model (what it answers and when) belongs to the peer agent; the env-level predictor stays the independent oracle the scoreboard compares against.
6. **Reset comes from `tb_top`/a control agent**, never from a functional driver.

## 3. Two roles, one interface: the shape that works

SystemVerilog cannot parameterize a modport type, so a single class cannot present two directions. The working shape:

```text
interfaces/<bus>_if.sv            # signals + mst_mp, slv_mp, mon_mp
agents/<bus>_agent/
  <bus>_req_agent.svh             # drives start/payload, watches done/response
  <bus>_rsp_agent.svh             # watches start/payload, drives done/response
  <bus>_seq_item.svh              # shared, role-independent fields
  <bus>_cfg.svh                   # shared: mode, latency knobs, active/passive
sva/<bus>_sva.sv                  # properties scoped per direction
```

The requester and the responder of the same contract are then interchangeable between benches — the mirror role is the same code with the modport flipped. Mixing two contract levels into one covergroup or one SVA module is what produces dead bins and dead assertions per build.

## 4. Acceptance test for "this agent is reusable"

Before claiming reuse, all four must hold:

| Check | How |
| :--- | :---|
| The agent compiles against its own interface only | its files reference no DUT-specific defines or other protocols |
| Direction is enforced by the type system | driver/monitor hold modports, not the full interface |
| Its assertions are scoped to its contract | separate SVA modules per contract level |
| Its coverage is scoped to its contract | separate covergroups per level, no cross-level crosses |

If any row fails, the agent is bench-specific: say so in the spec instead of presenting it as a VIP.

## 5. Migration ladder (cost vs benefit)

| Level | Change | Rough effort | Gain |
| :--- | :--- | :---: | :---|
| 0 | keep one DUT-wide interface, document the coupling | 0.5 h | honest scope statement, no reuse |
| 1 | split interfaces by contract + driver modports + reset ownership + move cross-protocol reads to events | 1–1.5 h + full regression | agents become liftable; direction enforced |
| 2 | build a shared package for the contract and rebuild the existing bench on it (two role-agents replacing one hybrid) | 4–6 h | one agent family serves several benches |
| 3 | integration bench with the real peer module as part of the DUT | 3–4 h | the physical-bus VIP is exercised for real |

Do level 1 first even when the request is the level-2 refactor: it removes the coupling that makes a shared package impossible, and it is verifiable with the existing test list.

## 6. Pitfalls specific to this split

- **A hybrid agent driving both ends of the bus** (request signals plus the peripheral's response line in one class) is the defect the split fixes; find it by grepping the driver for signals belonging to the opposite direction.
- **Modelled latency is not device timing.** If the bench parameterizes the peer's response time, the physical tract may impose a different minimum (bits per byte times strobe period). Mark the parameter as a model knob in the spec; otherwise coverage bins over it read as hardware configurations that do not exist.
- **Configurable protocol variants** (modes/polarity/phase) are configuration coverage: each build reaches one value, so per-build goals cannot hit every bin. Waive per build or merge UCDBs across builds and report the merged number.
- **Optional signals on one contract only** (chip select on the bus but not on the transfer engine): parameterize the interface (`HAS_CS`) or tie it off, rather than forcing every peer to model a signal the DUT does not have.
