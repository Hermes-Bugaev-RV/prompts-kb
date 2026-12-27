# Interface between an agent and the tool you are designing

Use when the spec defines how an LLM agent calls the tool (create, read, update operations), whatever the harness is.

## Choose the calling convention first

| Criterion | CLI plus a skill (markdown rules) | MCP server |
|---|---|---|
| What sits in context every turn | skill name and description | JSON schema of every tool |
| Where workflow rules, message format and examples live | the skill, as long as needed | tool descriptions, cramped |
| Long-lived process | none | one background process per server |
| Changing the interface | edit code and skill | also restart the agent |
| Subprocess environment | the terminal's environment: proxy, PATH | filtered down to a baseline set |
| Arbitrary text (titles, note bodies) | stdin or file only; shell quoting breaks | typed arguments |
| Bypassing the tool's validation | possible through the shell | impossible by construction |
| Debugging | run the same commands by hand | needs an MCP client |

Pick CLI plus a skill when the harness has a terminal and the operation set is small. Pick MCP when the harness has no shell, when typed arguments for arbitrary text matter more than operational simplicity, or when bypassing the tool must be impossible.

## What CLI plus a skill forces into the spec

- Non-interactive commands: no prompts, no progress bars.
- One JSON document on stdout behind a flag; diagnostics on stderr.
- Exit codes for outcomes (success, usage or validation error, conflict, not found, forbidden) instead of prose.
- Arbitrary text enters only as JSON on stdin or from a file; passing it as command-line arguments is rejected with a hint.
- A dry run on every mutating command; repeating an operation changes nothing.
- Short lists by default with limit and offset; full bodies on request.
- A skill file that carries: when to use it, the command reference, the propose → confirm → apply rule, the message format, the prohibitions. Keep the index description short; put the long reference in the skill's own `references/`.
- A guardrail for the shell: restrict the agent's toolset to what the job needs (terminal, skills, scheduler), disable file-editing tools, and detect out-of-band edits with a journal plus an integrity check.

## What to verify in the harness before fixing the choice

- How tool schemas enter context: always at startup, or on demand.
- How a skill reaches a scheduled run: attached to the job, or re-read each time.
- How to restrict the toolset for one agent, and when the change takes effect.
- Which environment variables a spawned subprocess inherits.
- How a scheduled script's output is delivered, and how silence is expressed (empty output, a token).
- Whether a missed scheduled run is caught up after the host was off, and within what window.

In Hermes these were verified as: tool schemas injected at startup, skills loaded on demand and attachable to scheduled jobs, toolsets toggled per agent, empty script output meaning silence. Re-check against the installed version's `--help` and docs before writing them into the spec.

## Keep the door open

Put the operations in a layer that does not know how it is called. A thin MCP wrapper over the same operations then costs a day, not a rewrite.
