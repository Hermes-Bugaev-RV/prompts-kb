---
name: technical-spec-authoring
description: Use when an idea must become a ТЗ, plan and tech list.
version: 1.2.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [planning, specification, architecture, research, design, documentation]
    related_skills: [plan, hermes-agent]
---

# Technical Spec Authoring

Turn an informal product idea into a document package the user can act on: a formal specification (ТЗ), a staged implementation plan, and a technology selection. The deliverable is documents; nothing is built or installed in this turn.

## When to Use

- «Изучи мою идею, составь ТЗ, план и перечень технологий» and similar requests.
- A new tool or system the user wants designed before anything is built.
- Answers to the package's open questions arrive, or a fact the design leans on changes: revise the package in place (step 8).

For a plan inside an existing codebase, use the `plan` skill. This skill produces the package a greenfield project starts from and hands the plan document to `plan`'s conventions.

## Procedure

### 1. Turn the idea into a requirement list

- Extract every bullet the user wrote into a numbered wishlist.
- Carry a traceability table (wish → spec section) into the spec: it is how the user checks that nothing was dropped.
- When a term is ambiguous, pick the most common reading, label it as an assumption, and add an open question. Do not silently choose.

### 2. Research the external facts before designing

- Verify every capability the design leans on against its primary source — spec, official docs, changelog — not memory: data formats, client support on the target platforms, scheduler semantics, sync options.
- Read long or paginated documentation by downloading the source and searching it locally, and edit long documents in place with checked replacements: `references/source-diving.md` (helper: `scripts/section.py`).
- Record each verified fact with its URL in an appendix. Mark what you could not verify as «проверить», together with the command or page that settles it.
- A CLI flag counts as verified only if it appears in the text you downloaded or in `--help` output.
- When the design will run on a specific host, check that host itself with read-only commands — versions, sudo rights, installed tools, mounts, network, proxy — and take CLI flags from `--help` there. The installed version can lag the docs, and an environment report from the user or another agent can be partly from memory. State the correction when the report and the host disagree.

### 3. Design by subtraction

- For each layer (storage format, editor/UI, sync, chat channel, scheduler, agent harness) find what already exists and reuse it. The value of a personal tool is the agent-facing layer, not one more editor.
- For the calling convention between the agent and the tool (CLI plus a skill, or an MCP server) and the requirements each choice forces, read `references/agent-tool-interface.md`.
- Write an explicit «не входит» section with reasons; it is what stops scope creep later.
- For anything an agent will change on its own, define the trust rule in the spec: propose → confirm → apply, plus a journal and a rollback path. An agent that edits the user's data silently kills adoption faster than a missing feature.
- Split proactive notifications into deterministic reminders (a script, no LLM) and agent-written reviews, and give reminders a silence rule for when there is nothing to say.
- Name the always-on host a proactive feature needs, and what happens when it is off.

### 4. Write the spec

Section order (Russian headings, as used with this user):

1. Резюме и трассировка требований.
2. Цель и критерий успеха.
3. Границы: входит / не входит.
4. Роли и термины.
5. Функциональные требования, пронумерованные.
6. Требования к агенту и к проактивным действиям, если они есть.
7. Нефункциональные требования.
8. Архитектура: схема и потоки.
9. Модель данных: структура папок, примеры файлов, таблицы статусов и переходов.
10. Интерфейсы: команды, инструменты, формат сообщений.
11. Критерии приёмки.
12. Допущения.
13. Открытые вопросы.
14. Приложение: проверенные факты с источниками.

Rules:

- Open with a legend — fact / assumption / recommendation — and keep the labels honest throughout.
- Write requirements as checkable statements (`задача без родителя — ошибка валидации`), not as restated wishes.
- Acceptance criteria carry numbers and states so someone else can check them.
- Write performance requirements as numbers a synthetic benchmark can check, and split them by operation: a full rebuild and an incremental update differ by an order of magnitude, so one figure for both misleads. When a measurement during implementation contradicts a target, correct the spec and say so — an unmet number left in the document becomes a false promise.
- Give the critique of the idea its own place: what was over-scoped, what was risky, what you changed and why.

### 5. Write the plan

Follow the `plan` skill for the document and its save location. For a multi-week greenfield project use its stage-level granularity: per stage the goal, deliverable, steps, verification, who does it (user or agent), and an ETA in hours. Give the total and a calendar estimate at the user's pace. Put what has to be installed in a table with purpose, target machine and time.

### 6. Write the technology selection

- One table per layer: option, pros, cons, verdict — including the alternatives you rejected and why.
- For every tool you add: what it is for, what happens without it, and whether the environment already has an equivalent. Say plainly when a tool is optional — this user questions each new dependency.
- Close with «чего делать не надо» and «что проверить перед стартом».

### 7. Save and reply

- Save the package as the `plan` skill describes for document packages: full documents in the new project's `docs/` (`01-TZ.md`, `02-PLAN.md`, `03-TECH.md`), a short plan with pointers under `.hermes/plans/`. Use a neutral working name and say it is a placeholder.
- Reply with the conclusion first, then what you changed in the idea and why, the stage table, the technology table, the open questions, and the file paths. Say plainly what was installed, run or read, and on which machine — a read-only check on another host counts.
- Do not paste the documents into the chat; the files carry the detail.

### 8. Revise the package when answers or new facts arrive

- Move each answered open question into a «Закрыты» list with the answer, and mark the matching assumption «Подтверждено» or rewrite it.
- Update every requirement, table and stage that depended on the answer — in the spec, the plan and the tech selection, not only in the section that held the question.
- Keep the stage table identical in the full plan, the short plan under `.hermes/plans/` and the chat reply. A stale copy misleads more than no copy.
- When the user proposes an architectural change, check its premises against the primary sources, then adopt it with the costs and the requirements it forces spelled out — not with a plain yes.
- When something changed on the host (an update, a new tool), re-run the read-only checks and the `--help` commands the package cites, and fix the sentences that quote the old values.
- Edit the documents with exact-string replacements checked against the file, not against memory: print the match count for every replacement and write only when all are 1. Report a mismatch by printing it — an exception or a non-zero exit inside `execute_code` can come back as empty output with a success status, so a failed edit looks like a silent no-op. See `references/source-diving.md`.
- Reply with what changed and why, and with the questions that are still open.

## Pitfalls

- Do not block on open questions when the user asked for a draft to study: write it with assumptions labeled and the questions at the end.
- Do not design from memory of what a tool supports — verify in step 2. One wrong `X supports Y` becomes a wrong architecture.
- Do not propose building an editor, sync, bot or scheduler when an open format plus an existing client covers the need.
- Do not make an agent the sole writer of the user's data without confirmation and rollback.
- Do not promise scheduled, agent-initiated messages without naming the always-on host and the catch-up behaviour.
- Do not quote the user's message as spec text; restate each bullet as a requirement.
