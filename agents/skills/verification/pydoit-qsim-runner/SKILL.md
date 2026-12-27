---
name: pydoit-qsim-runner
description: Use when editing the pydoit QuestaSim runner in dodo.py.
version: 1.0.0
author: Roman Bugaev, Hermes Agent
---

# pydoit-раннер QuestaSim (dodo.py + qsim/)

## Когда использовать

Правки в `dodo.py`/`scripts/py/dodo.py`, `scripts/py/qsim/`, `tb_defs*.py` или контракте
env-переменных с `scripts/tcl/qsim.tcl`; диагностика «задача не пересобралась».

Поведение раннера (например, печатать `** Error` из `sim.log` при ненулевом коде `vsim`) — предлагать
отдельным шагом, а не менять молча: в этом репозитории правки делаются только после явного
подтверждения пользователя, ветка ответвляется от `develop` для каждой независимой задачи.

## Структура (после refactor_ai/runner-modularization)

* `dodo.py` (корень) — диспетчер: только `DOIT_CONFIG` + восемь `task_*` (`scan`, `sim`, `regress`, `runs`, `coverage`, `visualizer`, `clear`, `lint`); делегирует движку subprocess-ом (`python -m doit -f scripts/py/dodo.py <task>`) с env `TB_DIR`, `QSIM_BUILD`, `BUILD_DIR`, `QSIM_RUNS_ROOT`.
* `scripts/py/dispatch/` — логика диспетчера (пути, params, discovery, scan, engine, regress, runs, coverage, artifacts, static_analysis).
* `scripts/py/dodo.py` — entry движка одного стенда: `CTX = build_context(...)`, `DOIT_CONFIG`, только `task_*`-обёртки.
* `scripts/py/qsim/` — `context.py` (Ctx), `config.py` (tb_defs + пути), `contract.py` (env-имена для tcl), `fs.py`, `questa.py` (vsim/vcover), `stages.py` (таблица стадий), `sim.py`, `verdict.py`, `coverage.py`, `debug.py`.
* `scripts/py/tests/` — pytest без QuestaSim.
* `scripts/py/tb_defs_common.py` — контракт `tb_defs.py`/`BUILDS`/архив `_runs` (общий у обоих раннеров).

## Корневой `dodo.py` (диспетчер) — после разбиения

`dodo.py` = 101 строка: docstring, `sys.path` shim, `DOIT_CONFIG`, семь `task_*`-обёрток. Логика в `scripts/py/dispatch/`: `paths.py` (корни и дефолты), `cli_params.py` (фабрики params), `discovery.py` (поиск окружений, сборка, env дочернего движка), `scan.py` (граф классов, тесты), `engine.py` (сборка команды + subprocess), `regress.py`, `runs.py`, `coverage.py`, `artifacts.py` (clear), `static_analysis.py` (lint).

Все 8 root-задач action-only (`uptodate: [False]`, без `targets`/`file_dep`/`task_dep`) — перенос логики не трогает `.doit/root.db`. `human_size`/`path_size`/`merged_ucdbs_of_builds` — один владелец в `tb_defs_common.py`.

**Разбивать корневой `dodo.py` — по `references/root-runner-refactor.md`** (порядок переносов, разрешение корня, инварианты, проверяемые без QuestaSim, тестуемость subprocess-обёрток).

## Жёсткие ограничения

1. pydoit ищет задачи только в namespace entry-файла (префикс `task_`); импортированные `task_*` работают, порядок в `doit list` = номер строки определения → все `task_*` держим в entry.
2. Имена задач, stamp-файлы `<BUILD_DIR>/.stamps/.<task>.done` и `dep_file` менять нельзя — это состояние `build/`.
3. `qsim.tcl` читает корень проекта как `PRJ_ROOT` (не `PROJ_ROOT`); Python передаёт оба — иначе tcl считает корень от своего файла.
4. `config_changed` сравнивает repr: передавать sorted-списки строк, не sets.

## Проверка без QuestaSim (проверено, doit 0.37.0)

```bash
VSIM_BIN=/bin/true VCOVER_BIN=/bin/true BUILD_DIR=/tmp/x QSIM_RUNS_ROOT=/tmp/x/_runs \
  python3 -m doit -f scripts/py/dodo.py compile      # wiring, deps, uptodate, clean
TB_DIR=<блок> python3 -m doit -f scripts/py/dodo.py list | diff - baseline_list.txt
TB_DIR=<блок> python3 -m doit -f scripts/py/dodo.py env -a | diff - baseline_env.txt
python -m pytest scripts/py/tests -q
```

Перед рефакторингом снимать baseline в `_no-commit/baseline/` и диффить после каждого шага. Для движка — `list`/`env -a` для 2-3 блоков (один с `BUILDS`, один subsystem). Для корневого диспетчера — не только `list`: без QuestaSim исполнимы и дают стабильный вывод `list`, `--help` **каждой** из 7 задач, `scan`, `scan -b <блок> --json`, `runs`, `clear --dry-run`, `regress --dry-run`, `coverage --dry-run`. Один лишь `doit list` подтверждает только то, что импорт не упал.

`lint` baseline требует `svsa` и инициализированного подмодуля `rtl` (`git submodule update --init --recursive`): без них задача падает на разрешении каталога проектов ещё до `--dry-run`, и снимать его нужно на машине пользователя.

Для проверки ветки «vsim упал» нельзя пред-записать `sim.log`: `run_simulation()` удаляет его перед
запуском. Подменяют `qsim.sim.run_questa_cmd` на функцию, которая пишет лог и возвращает `False`.
`/tmp` в песочнице может быть `noexec` — самодельный фейковый `vsim.sh` там не запускается.

## Где настоящая причина падения симуляции

Вердикт задачи — `Python Task failed: ... returned False`. При ненулевом коде `vsim` движок (после
`feat(runner): извлекает причины провала vsim`) сам печатает `** Error` / `Error loading design` из
`sim.log` и кладет их в `meta.json` архива прогона; `extract_tool_errors()` отсекает сводки
`Errors:`, `Note:`, `Warning:`. Ошибки `vopt`/`vlog` без этого читать в `build/<block>/<build>/sim.log`. `seed: unknown` — следствие, а не причина: зерно пишется после запуска, до
симуляции дело не дошло. Ненулевой код `vsim` при корректном раннере означает провал компиляции,
оптимизации покрытия или elaborации — раннер тут не виноват, винить его можно только после чтения лога.

## Новый флаг прогона (режим симулятора) — цепочка внедрения

Один режим прогонного симулятора (по образцу `coverage` / `vcd`) внедряется одной цепочкой
без второго источника правды:

1. `tb_defs_common.py::resolve_builds_spec` — ключи блока и сборки (наследование: значение
   сборки перекрывает значение блока), плюс `extra_env` если CLI-флаг не нужен.
2. `qsim/context.py` — поля в `Ctx`.
3. `qsim/config.py` — разрешение приоритета **CLI/env → `tb_defs.py` → default** и нормализация
   значения (env-override через `env_flag`/`os.environ`).
4. `qsim/contract.py` — имя env-переменной в `STATIC_ENV_KEYS` (всегда) или `RUNTIME_ENV_KEYS`
   (только на стадии `simulate`), и её установка в `child_env`.
5. `qsim/sim.py` — то, что зависит от конкретного теста (например, «xprop только для тестов из
   списка»), кладётся в `extra_env` рядом с `QSIM_DUMP`; значение режима пишется в `meta.json`.
6. `scripts/tcl/qsim.tcl` — чтение через `qsim_get` и сборка аргументов списком (`{*}$args`),
   печать режима в `[SIM]`-блоке.
7. `docs/commands.md` (таблица «Приоритет настроек») + `docs/OWNERS.md` (строка-владелец) +
   `scripts/README.md` (список полей `BUILDS`) — в том же коммите.

Флаги уровня **elaboration/vopt** (`-xprop`, `-voptargs`, `-coverage`) не трогают `vlog`: штампы
компиляции и `config_changed` менять не нужно, библиотека не пересобирается. Флаги уровня
компиляции (`-hazards`, `+cover=...`) — наоборот, попадают в `stages.py`/`config_changed`.

## Исключения из кодового покрытия в раннере: механизма нет

В `scripts/` исключения из кодового покрытия не поддержаны — `grep exclude` по `scripts/` находит
только `exclude_tests` в `tb_defs.py`. Если задача «добавить исключения» появится, точка врезки
известна: команда `coverage exclude` должна выполняться **в той же сессии `vsim`**, что и сохранение
UCDB, и до `coverage save -onexit` (иначе запись не попадёт в UCDB — синтаксис, границы и обязательные
условия разобраны в навыке `questa-cli-batch`, справочник по исключениям из покрытия).

Два ограничения, которые определяют место хранения списка исключений:

* `-srcfile` требует путь **как он был скомпилирован**; раннер резолвит `rtl_files` в абсолютные
  пути (`normalize_file_list` → `path.resolve()`), значит список исключений тоже должен быть
  абсолютным — иначе `coverage exclude` молча ничего не исключит.
* Прагма `// coverage off` в RTL неприменима: RTL в этом репозитории — зона «read-only»
  (AGENTS.md), а прагма правит исходник.

Исключение функционального покрытия — отдельная ось (`-cvgpath`), в отчёте не смешивается с кодовым.

## Pitfall: режим симулятора ≠ проверка

Включённый режим (X-propagation и подобные) сам ничего не проверяет: вердикт выносит
`verdict.py`, который видит только `UVM_ERROR`/`UVM_FATAL`, `>>> TEST STATUS: FAILED <<<` и
сводку `Errors:`. Сообщения, которые симулятор печатает как runtime-ассершены своего режима,
в эту цепочку не попадают — тест может PASS при реальных проблемах. Правило: вместе с режимом
добавлять детектор на стороне TB (SVA `$isunknown()` в `*_sva.sv` или скорборд) либо
подтверждать, что именно ловит `check_sim_status()`, и не объявать режим «проверяющим».

Отдельно: `BUILDS` — про параметризацию DUT, а не про режим симуляции. Сборка-режим
дублирует `build/<блок>/<cfg>/` и компиляцию того же стенда, раздувает регресс; режим
должен решаться тем же активным тестом/блоком, а не отдельной сборкой. `replay_command()`
содержит только `-t/-s/-c`-подобные параметры: knob, пришедший из env/CLI, в реплее
теряется, поэтому его надо фиксировать в `meta.json`.

Для Questa-специфичных фичей (например `$xprop_enable`/`$xprop_disable`) помнить: TB в этом
репозитории проверяются pyslang и Verilator и не содержат `ifdef` — Questa-системные задачи
в testbench без guards ломают статический анализ. Детали по фичам Questa —
`references/simulator-toggles.md`.

## Questa Visualizer (post-sim capture) — проверенные факты

Пара артефактов: `design.bin` (пишет viscom на этапе implicit vopt по
`-voptargs="+acc -debug -designfile <файл>"`) и `<тест>.qwave.db`
(`vsim -qwavedb=...+wavefile=<файл>`). `design.bin` не зависит от теста — одна
копия на сборку; база волн — на каждый тест, иначе тесты одной сборки перезаписывают
друг друга.

* `-qwavedb` **обязательно** начинается с `+`: `-qwavedb=+signal+class+wavefile=...`.
  Без leading `+` опции разбираются неверно.
* dumpspec (`+signal=<файл>`): строки `<depth> [flags] <item>`, комментарии **только**
  `//`; плохая строка (`#`) **или** несуществующий объект дают `FATAL DumpSpec ...` и
  `Simulation ending at [0 0]` — тест выглядит как «vsim exit code != 0», а не как
  ошибка конфигурации. Перед запуском vsim сверять каждый объект dumpspec с фактическими
  именами экземпляров в `tb_top.sv`; для интерфейсов использовать реальные имена
  (`tr_vif`, `bit_vif`), а не шаблонное `vif`. При прогоне, обрываемом на 0 ns и без
  UVM-выхода, искать в `sim.log` `FATAL DumpSpec`, `could not be located` и `[0 0]` до
  анализа `UVM_ERROR`/`UVM_FATAL`.
* `-debug` снимает оптимизации (Warning `vopt-10587`), `-qwavedb` отключает WLF, поэтому
  Visualizer-прогон несовместим с `-gui`/`wave.do`-путем через WLF в одном запуске.
* `$dumpvars` VCD живёт рядом с `qwave.db` (проверено): требование GTKWave не ломается.
  На направленном тесте dumpspec почти не экономит место (169.8 vs 169.9 KB); на CRT-стрессе
  qwave.db (1.39 MiB) меньше VCD (2.34–3.14 MiB), время прогона +0.8 с (1.5 → 2.3 с).
* Синтаксис Visualizer TCL — `wave add /tb_top/vif/sck`, а не `add wave sim:/...` из
  `wave.do`: скрипт GUI нужно пересобирать, иначе окно открывается без сигналов.
* Проверить артефакты без GUI: `visualizer -designfile design.bin -wavefile db -do "quit -f" -l log`
  → в transcript должны быть `Loaded design units`, `Loaded design hierarchy`,
  `Loaded waveform header`; состав сигналов — `qwave2vcd -wavefile db -designfile bin -outfile out.vcd`
  и `$var`-ы в полученном VCD. `vcd2qwave` даёт wave-only базу (без иерархии/UVM-классов).

## Вердикт задач: `regress` и `coverage` не эквивалентны

* `regress` возвращает `False` при любом FAIL → `TaskFailed - taskid:regress`,Shell-код `doit` ненулевой. Итог и команды реплея с сидом — в `build/_regress/<stamp>/summary.txt` (`passed N, failed M`), отдельные прогоны — в `build/_runs/<block>/<cfg>/<stamp>_<n>_<test>/sim.log`.
* `coverage` **не** анализирует вердикт теста: прогон с `UVM_ERROR > 0` всё равно даёт UCDB и `.rpt`, а сводка печатает `merged N, failed 0` — «failed» там про мерж UCDB, а не про тесты. Зелёное покрытие не является доказательством зелёной регрессии; статус блока всегда берётся из `regress`.
* У `coverage` нет `--seed` (параметры: `-b`, `-c`, `--all-cfg`, `--dry-run`, `-V`). Сид задаётся только в `sim`/`regress`; если покрытие снимают для воспроизводимости, сначала `regress --seed`, потом `coverage`.
* `lint` без аргументов требует Quartus-проект (`rtl/projects`): для блоков, у которых проекта нет, указывать `--paths <rtl- или tb-каталог>` (путь относительно корня worktree; native-формы `C:/...` работают, MSYS `/c/...` — нет). Если `svsa` не находит файлы правил репозитория, вызывать его напрямую с явными `--verible-rules .rules.verible_lint --verilator-config .rules.verilator_lint.vlt` — это обход поиска правил, а не отсутствие файлов.

## Что ловит тест контракта

`tests/test_contract.py` сравнивает имена `qsim_get|qsim_env_list` из `qsim.tcl` с
`STATIC_ENV_KEYS ∪ RUNTIME_ENV_KEYS ∪ TCL_ONLY_KEYS`: новая tcl-переменная, которую
Python не передаёт, падает тестом (стадия молча берёт дефолт из tcl).
