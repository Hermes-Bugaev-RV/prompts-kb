# Формат UVM-отчётов: кастомный report server и дисциплина verbosity

Раздел загружать, когда запрос звучит как «логи нечитаемые», «выровнять колонки», «лог должен
парситься Python» — или когда правка `uvm_info`-вызовов планируется массово.

## 0. Версию UVM определяет библиотека симулятора, а не README

Первое действие — прочитать заголовок реального `sim.log`: там строка вида `UVM-1.1d` и путь
`.../uvm-1.1d/src/...`. Инструкции репозитория могут заявлять другую версию; верить логу.

| UVM | базовый класс сервера | метод форматирования сообщения |
| :--- | :--- | :--- |
| 1.1d (bundled в Questa 2021–2024) | `uvm_report_server` — конкретный класс | `virtual function string compose_message(uvm_severity severity, string name, string id, string message, string filename, int line)` |
| 1.2 / IEEE 1800.2 | `uvm_report_server` — abstract, реализация `uvm_default_report_server` | `compose_report_message(uvm_report_message report_message, string report_object_name)` + `uvm_coreservice_t::get().get_report_server()` |

**`uvm_default_report_server` в 1.1d не существует.** `extends uvm_default_report_server` даёт `(vlog-13069) near "uvm_default_report_server": syntax error, unexpected IDENTIFIER` + `Error in class extension specification` — единственный рабочий базовый класс в 1.1d — `uvm_report_server`.

Код, написанный под 1.2 (`uvm_report_message`, `compose_report_message`), в 1.1d не компилируется.
Двуверсионный код — через `` `ifdef UVM_POST_VERSION_1_1 ``, тот же приём, что для `get_severity_count`.

## 1. Аудит до правок (метрики из существующих логов)

```bash
f=build/<block>/<build>/sim.log
grep -c 'UVM_structure|' "$f"                       # шум Questa-aware debug
sed -n '/--- UVM Report Summary ---/,/\*\* Report counts by id/p' "$f"
grep -rhoE 'UVM_(NONE|LOW|MEDIUM|HIGH|FULL|DEBUG)' --include='*.sv' --include='*.svh' tests \
  | sort | uniq -c                                  # распределение уровней по коду
```

Метрика «сколько символов съедает префикс до тела сообщения» — Python-однострочка над `sim.log`
(длина строки минус длина после `"] "`). Если распределение показывает, что почти все вызовы
`UVM_NONE`, фильтрование уровнем мертвенно: сначала перестроить уровни, потом форматировать.

## 2. Установка сервера

- `uvm_report_server::set_server()` обязан быть **до `run_test`**: строка `[RNTST] Running test…`
  печатается раньше первой фазы, поэтому регистрация в `build_phase` или
  `start_of_simulation_phase` её пропускает. Точка установки — `initial` верхнего модуля стенда,
  функцией вида `report_init()` сразу перед `run_test()`.
- `$timeformat(-9, 2, " ns", 10)` — там же; без него колонка времени в тиках прецизионности.
- Общий пакет (например `tests/block/common/<pkg>.sv`) подключается в `PKG_FILES` каждого блока
  относительным путём (`"../../common/<pkg>.sv"`) — precedent: общий `uart_pkg.sv`. Порядок —
  первым среди пакетов; `*_INCDIRS` для него не нужен, файл перечисляется явно.

## 3. Формат строки

`[%-5s] %11s %-10s %-26s | <body>` — severity, время, короткий ID, путь компонента, тело.

- `file(line)` — только для `UVM_WARNING`/`UVM_ERROR`/`UVM_FATAL`, и только basename: полный путь
  `C:/Repositories/.../x.svh` занимает половину строки.
- ID — короткий тег роли (`MON`, `DRV`, `SCB`, `COV`, `MOD`, `AGT`, `CFG`, `SEQ`, `TEST`); путь —
  без префикса `uvm_test_top.`. Для INFO это единственный способ получить короткий ID без
  переписывания сотен вызовов `uvm_info(get_type_name(), …)`.
- Многострочное тело (баннеры скорборда) резать по `\n` и выдавать каждую строку с тем же
  заголовком, иначе колонки расползаются.
- Questa транскрипт prependит `# ` к каждой строке: выравнивание считать с этим префиксом, а
  якоря парсеров писать `^#?`.
- Быстрый zero-code вариант, снимающий `file(line)` у всех severities сразу:
  `+define+UVM_REPORT_DISABLE_FILE_LINE` в `TB_DEFINES`. Годится только как эксперимент —
  он режет путь и у ошибок.

## 4. Контракты, которые нельзя сломать (проверять после правки)

| Контракт | Где | Что делать |
| :--- | :--- | :--- |
| `^\#\s*UVM_(ERROR\|FATAL)\s*:\s*(\d+)\s*$` | `scripts/py/qsim/verdict.py` | переопределять только `compose_message`; `summarize`/`report_summarize` не трогать |
| `>>> TEST STATUS: PASSED/FAILED <<<` | verdict и все скорборды | маркер остаётся дословным |
| `[RNTST]`, `[TEST_DONE]` | разбор старта и финиша | эти ID не должны исчезнуть |
| шум симулятора | аргументы `vsim` | снимается флагами, а не кодом TB — см. `pydoit-qsim-runner` → `references/simulator-toggles.md` |

## 5. Дисциплина уровней

| Уровень | Содержимое |
| :--- | :--- |
| NONE / LOW | этапы, конфиг теста, крупные вехи, итоговый статус |
| MEDIUM | одна транзакция — одна строка (короткая форма `convert2string`) |
| HIGH | полный дамп полей (`uvm_table_printer`), внутренние решения скорборда, FSM |
| FULL / DEBUG | потактовая активность на пинах, дампы очередей и регистров |

Уровень уже наследуется: `DEFAULT_VERBOSITY` блока и `default_verbosity` конкретной сборки в
`BUILDS` (см. `tb_defs_common.py`), CLI/env перекрывают оба.

## 6. Проверка формата без QuestaSim

1. pyslang-контур на новый пакет (`scripts/pyslang_check.py <block>`); если заглушка не знает
   `set_server` — расширять `assets/uvm_min_stub/`, а не менять код стенда.
2. **pyslang и Verilator не понимают встроенный метод строки `find()`** —
   «unknown built-in method 'find' on type 'string'». Подстрочный поиск писать через `len()`,
   индексацию и `substr()`: Questa его принимает, контур репозитория — нет, и такой код не
   проходит проверку перед коммитом.
3. Логичность выравнивания проверить без лицензии: перенести строковые helper'ы в изолированный модуль с локальным enum severity и запустить `verilator --binary --timing` — ширины колонок видны без симулятора (в этом зеркале `find` тоже заменяется сканом по индексам).
4. Общий пакет report server проходит TB-профиль Verible только с `begin/end` на **каждом** `if`, включая однострочный `if (x) return y;`, и с явным lifetime пакетной функции: `function automatic void report_init();` - без `automatic` rule `explicit-function-lifetime` даёт exit 1, хотя pyslang такую запись принимает.
5. Эффект формата и флагов `vsim` (`+UVM_NO_RELNOTES`, `-uvmcontrol=disable`) подтверждается только живым прогоном: до него `docs/` не трогать, документацию предлагать как follow-up. Перед тем как оставить флаг, на одном тесте сравнить с прогоном без флага `Sv_Seed = N` и процент coverage - обвязка симулятора не должна влиять на seeds и базы покрытия.
