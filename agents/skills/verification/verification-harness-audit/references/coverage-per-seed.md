# Покрытие по зёрнам (per-seed) в раннере QuestaSim

Справочник для анализа и проектирования хранения/анализа покрытия по зёрнам рандомизации CRT-тестов. Цифры и пути — по состоянию репозитория на момент проверки; номера строк могут смещаться, ориентироваться на имена функций/процедур.

---

## 1. Что раннер делает сейчас (проверенные факты)

Ниже — состояние после внедрения per-seed схемы (итог — §4). До внедрения UCDB был один на тест (`coverage/<test>.ucdb`) и перезаписывался каждым прогоном.

| Аспект | Поведение | Где смотреть |
|---|---|---|
| UCDB | Один на зерно теста: `build/<block>[/<cfg>]/coverage/seeds/<test>/<seed>.ucdb`; прогон перезаписывает UCDB своего зерна, другие зёрна не трогает; legacy top-level `<test>.ucdb` не пишется и в merge не берётся | `scripts/tcl/qsim.tcl` (`qsim_sim_coverage_args`), `tb_defs_common.py` (`seed_ucdb_path`, `seed_ucdbs_for_test`, `seed_ucdbs_of_build`) |
| Запись | `coverage save -onexit -codeAll -cvg -assert $QSIM_COVERAGE_UCDB` (регистрируется до `run -all`); перед этим tcl создаёт `[file dirname $QSIM_COVERAGE_UCDB]` и удаляет старый UCDB только этого зерна | `scripts/tcl/qsim.tcl`, `qsim_sim_save_coverage` |
| Зерно | `random` разыгрывается раннером до старта (`resolve_seed` в `qsim/verdict.py`) после цепочки `-s` → `QSIM_SEED` → `SEED`/`seed` (tb_defs, ключ сборки сильнее) → `random`; целое уходит в `QSIM_SEED`/`-sv_seed` без изменений | `qsim/sim.py` (`run_simulation`), `qsim/verdict.py` |
| Отчёты | На прогон — UCDB + `<seed>.rpt` рядом с ним; HTML теста — `coverage/html/<test>/index.html` (перестраивается для последнего зерна); merged rpt/html — только для merged UCDB | `qsim/coverage.py` (`write_seed_reports`, `write_coverage_reports`) |
| Регресс | Без изменений: один прогон на тест, одно зерно на запуск; multi-seed `--seeds` в regress отложен — накопление идёт между запусками `regress` | `dispatch/regress.py` (`collect_regress_jobs`, `_run_one_job`) |
| Merge | `doit coverage` по умолчанию берёт все `seeds/<test>/*.ucdb`; `--latest` — самый свежий по mtime файл на тест; `--rank` вместо merge запускает `vcover ranktest` по зёрнам каждого теста (≥2 зерна, с `--all-cfg` несовместим); `--all-cfg` мержит `<block>_merged.ucdb` сборок | `qsim/coverage.py` (`merge_coverage`, `rank_coverage`), `dispatch/coverage.py` (`block_coverage_ucdbs`, `run_coverage`) |
| Ретенция | `QSIM_SEEDS_KEEP` → `SEEDS_KEEP`/`seeds_keep` в tb_defs → 10; `0` — без лимита; удаляются старые UCDB зёрен теста вместе с `.rpt`, UCDB текущего прогона защищён | `tb_defs_common.py` (`prune_seed_ucdbs`), `qsim/config.py`, `qsim/sim.py` |
| Инвалидация | Автоматической нет (осознанно без манифеста): после правки RTL/TB нужен `doit clear`/`doit clear -b <block>`, иначе старые зёрна вольются в merge; предупреждение в `docs/commands.md` | `docs/commands.md` |
| Архив прогонов | `build/_runs/<block>/<cfg>/<run_id>/`: `meta.json` (`seed.requested/effective`, пути `coverage.ucdb/rpt/html` на per-seed файлы), `sim_seed.txt`, лог; копия UCDB — при `QSIM_ARCHIVE_COVERAGE=1`; ретенция `QSIM_RUNS_KEEP` (10) удаляет каталог прогона целиком | `config.py` (`copy_run_coverage`), `tb_defs_common.py` (`archive_run`, `prune_runs`) |
| Очистка | `doit clear` удаляет каталог сборки (включая `coverage/`), но не `_runs/` | `dispatch/artifacts.py`, `qsim/fs.py` |

---

## 2. Стоимость хранения (замер)

- UCDB теста: ~16 КБ (маленький дизайн, типы `sbcetf` + cvg + assert).
- Каталог `coverage/` сборки: ~48 МБ — почти всё это аннотированные HTML-отчёты (`coverage/html/<test>/...`).

Вывод: хранить UCDB на зерно дёшево; генерировать `rpt`/`html` на зерно — нет. Per-seed = только UCDB (txt по запросу), полный `rpt` + `html` — для merged.

---

## 3. Три возможные цели (разные решения)

| Цель | Что нужно | Хранить все зёрна постоянно? |
|---|---|---|
| Накопление покрытия для closure | multi-seed прогон + merge всех зёрен; инвалидация при смене сборки | да, хотя бы последние K зёрен или кумулятивный merged |
| Оценка вклада зерна / насыщение | `vcover ranktest` / `diff` / `-testextract` по UCDB зёрен; ответ «сколько зёрен достаточно» | достаточно архива последних прогонов или временного набора |
| Трассируемость (какое зерно дало бин/упало) | `meta.json` + `sim_seed.txt` уже есть; копия UCDB по `QSIM_ARCHIVE_COVERAGE=1`; у `_runs` своя ретенция | да, но это архив, а не вход merge |

---

## 4. Реализованная схема per-seed (итог)

1. **Раскладка:** `build/<block>[/<cfg>]/coverage/seeds/<test>/<seed>.ucdb` (+ `<seed>.rpt` рядом); HTML последнего зерна — `coverage/html/<test>/index.html`; legacy top-level UCDB не читается. Вложенность не попадает в плоский `glob("*.ucdb")` и не конфликтует с `html/`.
2. **Зерно:** раннер разыгрывает `random` → целое в `sim` (`resolve_seed`) после цепочки приоритетов `-s` → `QSIM_SEED` → `SEED`/`seed` (tb_defs, ключ сборки сильнее переменной блока) → `random`; целое из tb_defs/окружения/CLI уходит в `-sv_seed` без изменений. `doit regress` по умолчанию передаёт в дочерний `sim` `-s random` и тем самым перекрывает `SEED` из tb_defs — поведение сохраняемое, проверять тестом (`doit sim` с `SEED=42` получает 42; `SEED="random"` становится числом в имени UCDB и `sim_seed.txt`).
3. **Регресс:** не меняется; новое зерно на тест появляется от нового запуска `doit regress` (`-s random` по умолчанию). Multi-seed `--seeds N` отложен; хранилище и контракт `sim` ключуются по seed, поэтому он добавляется позже без переделки merge/отчётов.
4. **Merge:** `doit coverage` по умолчанию мержит все зёрна всех тестов; `--latest` — последнее зерно на тест (старое поведение); `--rank` — `vcover ranktest` по зёрнам теста (основной merge остаётся плоским, без `-testassociated`); `--all-cfg` без изменений.
5. **Ретенция:** `QSIM_SEEDS_KEEP` (default 10, `0` — без лимита) / `SEEDS_KEEP` / `seeds_keep`; удаляет старые UCDB + `.rpt` и защищает UCDB текущего прогона.
6. **Инвалидация:** выбран вариант без манифеста — дисциплина `doit clear` с предупреждением в `docs/commands.md` (риск молчаливого смешения версий RTL/TB остаётся осознанно). Надёжная альтернатива при ужесточении требований — манифест подписи сборки `coverage/seeds/.build.json` (файлы + include-зависимости, defines/incdirs, generics, имя сборки) с очисткой seeds при расхождении.
7. **Область:** механизм общий для всех тестов, без фильтра `*_crt_*` (машинного признака CRT в репозитории нет).
8. **Документация:** `docs/commands.md` (coverage, sim/зерно, таблица приоритетов), `scripts/README.md`.

---

## 5. Нативные возможности QuestaSim (проверено на 2024.1)

- `coverage save [-onexit] [-codeAll] [-cvg] [-assert] [-testname <name>] <file>` — имя теста в UCDB (`vsim -c -do "help coverage save; quit -f"`). Допустимы `[A-Za-z0-9_]`.
- `vcover testnames <ucdb>` — список имён тестов в UCDB; у merged-базы после обычного мержа имена тестов видны (проверено на `spi_master_merged.ucdb`).
- `vcover report -testextract <name_or_pattern> ... <merged.ucdb>` — покрытие одного теста из merged; только текст/XML, HTML не поддерживается. На обычном (не test-associated) merged падает с `** Error: (vcover-6863) The coverage database is not a test-associated merge.` — нужен `-testassociated` мерж. `vcover report -testdetails` / `-testattr -details` показывают атрибуты теста из UCDB: `TESTNAME`, `SEED`, `VSIMARGS`, `DATE`, `CPUTIME`, `ORIGFILENAME`; `SEED` пишется даже при запуске с `-sv_seed random`.
- `vcover merge ... -testassociated` — сохранять тест-ассоциированные данные на каждом уровне мержа; обычный мерж их теряет (в UCDB остаются только имена для `testnames`). Имена тестов во входах должны быть уникальными: в 2024.1 две записи с одинаковым TESTNAME молча схлопываются в одну (в других версиях — `vcover-6854 Multiple test data records with the same name`), поэтому зерну нужно имя `<test>_<seed>` через `coverage save -testname`.
- `vcover ranktest [options] <ucdb>...` — ранжирование тестов/зёрен по вкладу в покрытие: `-goal [type] <percent>`, `-metric {aggregate|total}`, `-fewest`, `-cputime`, `-maxtests`, `-maxcpu`, `-rankfile`, `-groupby`, `-iterative|-testassociated`. По обычным per-seed UCDB (файл на зерно) работает без test-associated мержа и без лицензии; выводит таблицу `Rank TotalCov Testname` и итоги, `-rankfile` пишет разбираемый файл. Кандидат для ответа «сколько зёрен/тестов нужно для цели».
- `vcover diff <a.ucdb> <b.ucdb> [-scope <path>] [-diffsfile <file>]` — разница двух UCDB (вклад нового зерна).
- `vcover -help` и `vcover <subcmd> -help` лицензию не требуют; `vsim -c -do "help ...; quit -f"` — синтаксис команд активной версии.

---

## 6. Ловушки диагностики

- `vsim` пишет `transcript` в текущий каталог даже для `help` — запускать пробы из scratch-каталога или удалять файл; рабочее дерево репозитория не должно меняться.
- `doit coverage` удаляет старый `<block>_merged.ucdb` **до** вызова `vcover`: на машине без рабочего `vcover` такой «прогон для проверки» стирает уже собранное покрытие. Для проверки оркестрации подменять `run_block_stage`/`VCOVER_BIN` заглушкой.
- При `random` зерно не известно до старта, а путь UCDB уже передан в tcl — не планировать раскладку по seed без одного из трёх механизмов из §4.2.
- «Только CRT» по имени теста (`*_crt_*`) — эвристика: машинного признака CRT в репозитории нет.

---

## 7. Грабли реализации и проверка

- **UCDB в QuestaSim 2024.1 — файл, а не каталог.** Перечисление зёрен с фильтром `is_dir()` молча возвращает пусто, а удаление каталога (`remove_tree_best_effort`) для файла ничего не делает: старый `<block>_merged.ucdb` остаётся до `vcover merge -out`. Принимать и файл, и каталог (`path.is_file() or path.is_dir()`), а старые UCDB удалять helper'ом, который умеет `unlink`.
- **`coverage save -onexit` с вложенным путём падает с `vsim-7`, если родительского каталога нет.** `qsim_sim_coverage_args` должен делать `file mkdir [file dirname $::COVERAGE_UCDB]` (одного `file mkdir $::COVERAGE_DIR` мало для `coverage/seeds/<test>/<seed>.ucdb`); без этого тест формально PASS, но FAIL по `Questa errors = 1`.
- **Ретенция защищает UCDB текущего прогона:** mtime может совпасть, поэтому `prune_seed_ucdbs(..., protect=ucdb)` исключает его из кандидатов на удаление.
- **Проверка end-to-end без порчи `build/` репозитория:** запускать дочерний движок напрямую с `TB_DIR=<абс. путь>`, `QSIM_BUILD=<cfg>`, `BUILD_DIR=<scratch>`, `QSIM_RUNS_ROOT=<scratch>/runs`: `py -3.13 -m doit -f scripts/py/dodo.py sim -t <test> -s 42`. Корневой `doit sim` перезаписывает `BUILD_DIR` через `block_child_env`, поэтому для изоляции нужен именно дочерний движок. Проверить: `seeds/<test>/42.ucdb` и `42.rpt`, HTML в `coverage/html/<test>/`, пути в `meta.json`; второй seed → `coverage_merge` берёт оба, `coverage_merge --latest` — один, `coverage_rank` вызывает `vcover ranktest`; `QSIM_SEEDS_KEEP=2` чистит старые UCDB+`.rpt`; `QSIM_SEED=7` не переигрывается; запуск без `-s` печатает `requested=random effective=<число>`.
- **Тесты раннера:** в этом окружении pytest/doit стоят в Python 3.13 (`py -3.13 -m pytest scripts/py/tests -q`, `py -3.13 -m doit ...`); `python` из PATH — venv без pytest.
