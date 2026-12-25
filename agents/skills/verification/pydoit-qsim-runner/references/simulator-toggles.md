# Режимы прогона QuestaSim: где включаются и что проверяется

Справочная глубина для внедрения фич симулятора в `qsim.tcl` / `scripts/py/qsim/`. Синтаксис
опций меняется по версиям Questa — перед правкой снимать справку с установленной
инсталляции: `vsim -help | grep -i <фича>`, `vopt -help`, `vlog -help`.

## X-propagation (`xprop`)

* Включается на этапе оптимизации, **не** компиляции: `vopt -xprop[,mode=<pass|resolve|xtrap|none>][,object=<objectSelection>]`. У `vlog`/`vcom` опции `-xprop` нет.
* В two-step flow (`vsim` сам вызывает `vopt`) аргументы `vopt` идут через `-voptargs="..."` — в нашем стенде это `vsim -voptargs=+acc` в `qsim_stage_simulate`, туда добавляется `-xprop,mode=...`.
* Runtime-управление: Tcl-команды `xprop enable`, `xprop disable`, `xprop status`, `xprop assertlimit <n>`. Работают только если `vopt` запускался с `-xprop`: `xprop status` возвращает `-1` = «xprop не было в vopt», `0` = «отключено, но в vopt было».
* System-задачи `$xprop_enable` / `$xprop_disable` — с Questa 2024.1; при конфликте Tcl-команды и системной задачи побеждает последняя выполненная; `-xprop_disable=timezerocorrupt` (с 2024.2) отключает xprop для времени 0.
* С кодовым покрытием совместимость отдельная: `-xprop_enable=codecoverage`.
* Область применения (`object=...`) — селектор иерархии в стиле `+acc`; в стендах репозитория экземпляр DUT во всех `tb_top.sv` называется `dut`, поэтому область `+/dut`, чтобы не «отравить» TB/UVM-окружение.
* Pitfall: `object=dut` (голое имя экземпляра) vopt трактует как имя модуля и выдаёт
  `vopt-2108 Cannot find module 'dut'`; xprop остаётся выключенным, а `xprop status`
  возвращает `0` (было в vopt, но disabled). Рабочие формы — имя модуля
  (`object=crc32_byte`) или путь (`object=/tb_top/dut`, `object=+/dut`); после фикса
  статус для `pass` должен быть `2`.
* `xprop status` = 0 означает «в vopt было, но выключено»; проверка вида
  `elseif {$xprop_status < 0}` такой прогон пропускает. Сравнивать статус с
  запрошенным режимом (`pass` = 2, `resolve` = 3, `xtrap` = 1) и на несовпадение
  выдавать warning/fail, иначе битый селектор снова пройдёт молча.
* Стоимость: типично +10–20 % времени симуляции на включённых тестах.
* Pitfall `qsim_get`: `upvar #0 $name value` + `set value $::env($name)` пишут значение в
  глобал с именем переменной, поэтому второй вызов `qsim_get` в том же tclsh-процессе
  возвращает первое прочитанное значение, а не новое из окружения. Режим теста должен быть
  зафиксирован в окружении до `source qsim.tcl` (это делает `sim.py::extra_env`), а не
  меняться изнутри tcl.
* Методологически: xprop убирает X-оптимизм RTL (X в `if`/`case`-условии не «схлопывается»), но сам по себе не создаёт вердикт — нужен детектор на стороне TB.
* Какой режим применён к конкретному тесту, видно только из архива прогона: `meta.json` содержит `mode`, `scope` и список тестов-фильтр; по одному `sim.log` этого не восстановить.
* Следствие для эталонной модели: поведенческая модель написана под одну X-семантику RTL (`==`, где X в условии схлопывается в false, — это режим без xprop). При `mode=pass` тот же DUT ведёт себя иначе, и расхождение «модель неверно обрабатывает X» оказывается расхождением режимов симуляции. Фиксировать режим до вердикта.

## Сопоставление «фича → стадия»

| Фича | Где включается | Влияет на штампы pydoit |
| :--- | :--- | :--- |
| `-xprop` | `vopt` (через `-voptargs` в `vsim`) | нет |
| `-hazards` | `vlog` (и `vsim`) | да — аргументы компиляции |
| `+cover=<типы>` | `vlog`, RTL-стадия | да (`config_changed` по defines/incdirs) |
| `-coverage -assertdebug` | `vsim` | нет |
| `-sv_seed`, `-g<param>=<val>` | `vsim` | нет |
| `+DUMP=1` | plusarg, читает `tb_top` | нет |
| `+UVM_NO_RELNOTES` | `vsim` | нет |
| `-uvmcontrol=disable` | `vsim` | нет |

## Проверка режима без лицензии QuestaSim

Раннер проверяется без симулятора: `VSIM_BIN=/bin/true` + `doit -f scripts/py/dodo.py env -a`
(значение knob должно появиться в выводе) и `pytest scripts/py/tests -q` — тест контракта ловит
tcl-переменную, которую Python не передаёт. Сам факт применения опции виден только в `sim.log`
на реальной машине, поэтому в tcl печатать режим строкой `[SIM] ...`: проверка сводится к
`grep -i xprop build/<блок>/sim.log`.

## Шум UVM в `sim.log`

* UVM-aware обвязка Questa (structure dump, relnotes) добавляет порядка 30 служебных строк на
  тест и съедает половину ширины каждой строки отчёта. Снимается флагами `vsim`, а не кодом TB:
  `+UVM_NO_RELNOTES` убирает пути к файлам в relnotes, `-uvmcontrol=none` отключает
  UVM-aware debug package.
* `-uvmcontrol=none`, **не** `disable`: по мануалу Questa `disable` не загружает `questa_uvm_pkg`
  и **меняет seeding UVM-рандомизации** — seeds регресса перестают воспроизводиться. `none`
  выключает все UVM-aware функции, но сохраняет seeding («Preserves seeding with other options
  except disable»). Давать **только в batch-режиме** (`[qsim_batch]`): в GUI Structure window
  обвязка нужна, и снятие её в интерактивном прогоне ломает то, зачем её включали.
* Перед тем как оставить флаг, на одном тесте сравнить прогон с флагом и без: `Sv_Seed = N` и
  процент coverage должны совпасть. Обвязка не должна влиять на seeds и на базы покрытия — это
  единственный способ убедиться, что «чище лог» не означает «другой прогон».
* Формат самого сообщения (колонки severity/время/ID/путь) меняется не флагом, а кастомным
  `uvm_report_server`; см. `building-uvm-block-env` -> `references/uvm_report_format.md`.
* Любая правка аргументов `vsim` должна проходить `pytest scripts/py/tests -q`: контракт
  `qsim_get`-имён в `scripts/py/qsim/contract.py` ловит переменную, которую tcl читает, но Python
  не передаёт.
