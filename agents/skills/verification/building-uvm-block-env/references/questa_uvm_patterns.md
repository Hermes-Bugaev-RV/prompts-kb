# Правила QuestaSim 2021.1+, совместимость с Verible/Verilator и эталонные паттерны UVM 1.2

Документ загружается на **Шаге 3** непосредственно перед генерацией файлов `<dut>_uvm_tb/`. Соблюдение приведённых правил гарантирует прохождение `validate_uvm_tb.py` (`pyslang` + `svsa`) с первого раза и безошибочную компиляцию/элаборацию в QuestaSim 2021.1+.

---

## 1. Чек-лист жёстких правил генерации кода

### 1.1. Инварианты QuestaSim 2021.1+ (Windows & Linux)
1. **ASCII-гигиена рантайма:** любые строковые литералы `"..."` в исполняемом коде (`uvm_info`, `uvm_warning`, `uvm_error`, `uvm_fatal`, `$display`, `$sformatf`, `$error`) — **только на английском языке (ASCII)**. Кириллица разрешена исключительно в комментариях `//` и `/* */`.
2. **Запрет `bind` внутрь экземпляра `interface` (IEEE 1800-2017 §25.9):**
   - Никогда не пишите `bind s_vif <iface>_sva ...`: в SystemVerilog нельзя инстанцировать `module` внутри `interface`, а интерфейс с `bind` запрещено присваивать в `virtual interface` (`uvm_config_db#(virtual <iface>_if)::set` падает при компиляции).
   - Подключайте SVA-модули к `tb_top` (или к `u_dut`): `bind tb_top <iface>_sva #(...) u_s_sva (.clk(s_vif.clk), ...);`.
3. **Защита от `(vsim-7033)` на `clocking block`:**
   - В QuestaSim переменная интерфейса (`logic`), объявленная как `output` или `inout` в любом `clocking block`, получает статический драйвер на этапе элаборации **даже если агент пассивен (`UVM_PASSIVE`) и драйвер не создавался**.
   - Если один тип интерфейса `<iface>_if` инстанцируется и на входе DUT, и на выходе DUT (либо сигнал коммутируется через `assign`/`always_comb` в `tb_top`), **не объявляйте `output` внутри `clocking block`**. Используйте `clocking mon_cb @(posedge clk); default input #1step; input ...; endclocking` для чтения без гонок, а запись ведите через направленные `modport` (`mst_drv_mp`, `slv_drv_mp`) неблокирующим присваиванием `<=` на `@(posedge vif.clk)`.
   - Сужение `virtual <iface>_if` до модпорта выполняется простым присваиванием: `mst_vif = cfg.vif;` (запись `cfg.vif.mst_drv_mp` не является выражением в IEEE 1800).
4. **Чистота фабрики и пакетов:**
   - Абстрактные базовые классы (`<dut>_base_test`) объявляйте `virtual class` **без** макроса `` `uvm_component_utils ``.
   - Каждый зарегистрированный в фабрике наследник обязан реализовать все `pure virtual` методы предков.
   - Запрещены `$root`, блоки `program`, макросы `uvm_field_*`, оператор `force` и вендорные дампы (`$fsdbDump*`, `$shm_open`).
   - Для совместимости одновременно с предкомпилированной библиотекой QuestaSim `-L mtiUvm` (UVM 1.1d) и чистым UVM 1.2 не используйте `starting_phase` в последовательностях (управляйте `objection` только в `base_test::run_phase`) и оборачивайте чтение `uvm_report_server` в `` `ifdef UVM_POST_VERSION_1_1 `` (см. скелет `base_test` ниже).

5. **Действие ассерта — `` `uvm_error ``, а не `$error`:** вердикт теста и разбор лога раннером строятся по `uvm_report_server` / строке `UVM_ERROR: N`, а `$error` живёт только в транскрипте симулятора — прогон с упавшим ассертом иначе уходит как PASSED. `tb_top` уже импортирует `uvm_pkg`, поэтому `` else `uvm_error("[SVA]", "...") `` доступен без обвязки; строка — ASCII.

### 1.2. Правила чистого прохождения Verible (`assets/tb.verible_lint`) с первой попытки
- **Точка с запятой после UVM-макросов запрещена (`+uvm-macro-semicolon`):** пишите `` `uvm_info("ID", "msg", UVM_LOW) `` и `` `uvm_component_utils(my_cls) `` **без `;` на конце**.
- **Совпадение имени при `create` (`+create-object-name-match`):** имя строкового аргумента обязано совпадать с именем переменной: `m_agt = stream_agent::type_id::create("m_agt", this);` (для элемента массива — используйте локальную переменную с совпадающим именем и затем присваивайте в массив).
- **Именование (`naming`):**
  - Имена `constraint` оканчиваются на `_c`: `constraint idle_cycles_c { soft idle_cycles inside {[0:4]}; }`. Правило — regex `([a-z0-9]+_)+c`, то есть имя обязано **заканчиваться** на `_c`; привычная форма с префиксом `c_idle_cycles` отклоняется.
  - Имена `enum` — `lower_snake_case` с `_e` или `_t` через `typedef`: `typedef enum logic [1:0] { ... } op_mode_e;`.
  - Имена `struct` — `lower_snake_case` с `_t` через `typedef`.
  - Имена параметризованных типов (`#(type ...)`) — `lower_snake_case` с суффиксом `_t` (например, `#(type item_t = my_seq_item)`).
  - Имена интерфейсов оканчиваются на `_if`, имя пакета совпадает с файлом (`<dut>_tb_pkg` в `<dut>_tb_pkg.sv`), имя модуля совпадает с файлом (`tb_top` в `tb_top.sv`, `<iface>_sva` в `<iface>_sva.sv`).
  - Имена сигналов и переменных — `lower_snake_case` (`[a-z_0-9]+`); параметры/локальные параметры — `UPPER_SNAKE_CASE`; макросы защиты `.svh` — `UPPER_SNAKE_CASE` без двойных подчёркиваний в начале.
- **Блоки и директивы:**
  - Всегда ставьте явные `begin ... end` в `if`, `for`, `forever`, `foreach`, `initial`, `always`, `always_comb`, `always_ff`. (В `do begin ... end while (cond);` и в `assert property (...) else $error(...);` лишний `begin` после `while`/`else` не нужен).
  - Каждая директива `` `endif `` обязана иметь комментарий с точным именем открывающего макроса: `` `endif // STREAM_DRIVER_SVH `` (включая вложенные `` `ifdef ``!).
  - Функции и задачи вне классов (в `package` или `module`) объявляйте с явным `automatic`: `function automatic ...`.
  - Неиспользуемый возврат функции оборачивайте в `void'(...)`, а `randomize()` проверяйте через `if (!req.randomize())`.
  - Длина строки ≤ 120 символов, переводы строк строго LF (`\n`), без табуляций и хвостовых пробелов.
- **Ловушки TB-профиля, проверенные реальным Verible 0.0-4300:**
  - `explicit-begin` срабатывает и на однострочных формах `always #5 clk = ~clk;` и `always_comb x = a | b;` — пишите `begin ... end` даже для одной строки (в `tb_top` это генератор тактов и `always_comb` сборки `reset`).
  - Пакетные `localparam` (золотые векторы, константы модели) объявляйте в самом пакетном `.sv`, а не в отдельном `.svh`: Verible линтит include-файл как самостоятельный unit и выдаёт `proper-parameter-declaration` на каждый `localparam`.
  - `` `uvm_warning `` входит в запрещённые макросы (`forbidden-macro`), а замена на функцию `uvm_report_warning(...)` даёт ложную ошибку препроцессора `preprocessing error at token \`uvm_fatal : might not be defined before` на первом UVM-макросе файла. Не боритесь с линтером и не рассчитывайте на `// verible-lint waive=` — перестройте ветку (например, `uvm_error` плюс явный флаг `allow_empty_run` в конфиге).

---

## 2. Эталонные скелеты компонентов (0 внешних VIP)

### 2.1. Интерфейс (`interfaces/<iface>_if.sv`) и SVA (`interfaces/<iface>_sva.sv`)

```systemverilog
`timescale 1ns/1ps
`ifndef STREAM_IF_SV
`define STREAM_IF_SV

// Потоковый интерфейс с управляемым сбросом reset_req и защитой от vsim-7033
interface stream_if #(
  parameter int DATA_W = 64
) (
  input logic clk,
  input logic rst_n
);
  logic              valid;
  logic              ready;
  logic [DATA_W-1:0] data;
  logic              err;
  logic              reset_req           = 1'b0;
  bit                has_checks          = 1'b1;
  bit                has_liveness_checks = 1'b1;

  clocking mon_cb @(posedge clk);
    default input #1step;
    input valid;
    input ready;
    input data;
    input err;
  endclocking

  modport mst_drv_mp (output valid, data, input ready, clk, rst_n);
  modport slv_drv_mp (output ready, input valid, data, clk, rst_n);
  modport mon_mp     (clocking mon_cb, input clk, rst_n);
endinterface : stream_if

`endif // STREAM_IF_SV
```

```systemverilog
`timescale 1ns/1ps
`ifndef STREAM_SVA_SV
`define STREAM_SVA_SV

module stream_sva #(
  parameter int DATA_W   = 64,
  parameter int MAX_WAIT = 32
) (
  input logic              clk,
  input logic              rst_n,
  input logic              valid,
  input logic              ready,
  input logic [DATA_W-1:0] data,
  input bit                has_checks,
  input bit                has_liveness_checks
);
  property p_no_x_ctrl;
    @(posedge clk) disable iff (!rst_n || !has_checks)
    !$isunknown({valid, ready});
  endproperty
  a_no_x_ctrl: assert property (p_no_x_ctrl)
    else $error("[SVA] Control signals contain X/Z out of reset");

  property p_hold_until_ready;
    @(posedge clk) disable iff (!rst_n || !has_checks)
    (valid && !ready) |=> (valid && $stable(data));
  endproperty
  a_hold_until_ready: assert property (p_hold_until_ready)
    else $error("[SVA] Payload or valid changed before ready handshake");

  property p_ready_liveness;
    @(posedge clk) disable iff (!rst_n || !has_checks || !has_liveness_checks)
    valid |-> ##[0:MAX_WAIT] ready;
  endproperty
  a_ready_liveness: assert property (p_ready_liveness)
    else $error("[SVA] Ready did not assert within MAX_WAIT cycles");
endmodule : stream_sva

`endif // STREAM_SVA_SV
```

#### SVA внутри `tb_top`: граница первого/стартового такта

Когда свойство должно действовать «со второго такта» (снятие стартового сброса, первый фронт, release по включению), не вводите флаг стенда под `disable iff`: он пишется тем же фронтом, который сэмплирует ассерт, и на граничном такте даёт ложное нарушение на законном первом цикле. Границу задаёт сам такт:

```systemverilog
// «Это первый фронт»: до него clk был 0
property p_startup_high;
  @(posedge clk) (!$past(clk)) |-> (out === 1'b1);
endproperty

// «Каждый такт, кроме первого»: ##1 сверяет сэмплы следующего фронта
property p_transparent;
  @(posedge clk)
  ##1 (out === in);
endproperty

a_transparent: assert property (p_transparent)
  else `uvm_error("[SVA]", "out does not follow in after startup")
```

`##1` даёт ровно нужную семантику: один законный стартовый такт исключён без состояния стенда, а незавершённый поток на последнем фронте ошибкой не является.

#### SVA в bound-модуле: сырые сигналы, а не clocking block

Свойство само сэмплирует операнды в preponed-области на своём событии, а `default input #1step` у clocking block даёт тот же самый сэмпл — поэтому SVA-модуль принимает портами сырые `logic` и `clk`, и это не упрощение, а эквивалент. Clocking block нужен свойству только при другом skew (`input #1ns` для «установившегося» выхода) или когда свойство объявлено внутри интерфейса рядом с `mon_cb`. Передать clocking block в bound-модуль нельзя: это не тип порта модуля, а тащить интерфейс целиком ради `mon_cb` ломает и modport-дисциплину, и Verilator-контур (интерфейс должен остаться UVM- и cb-независимым). Не смешивайте cb-сигналы и сырые в одном свойстве — разные моменты сэмплирования дают off-by-one.

### 2.2. Элемент последовательности (`agents/<iface>_agent/<iface>_seq_item.svh`)

```systemverilog
`ifndef STREAM_SEQ_ITEM_SVH
`define STREAM_SEQ_ITEM_SVH

class stream_seq_item extends uvm_sequence_item;
  `uvm_object_utils(stream_seq_item)

  rand logic [63:0] data;
  rand int unsigned idle_cycles;
  bit               err;
  int unsigned      port_id;

  constraint idle_cycles_c {
    soft idle_cycles inside {[0:4]};
  }

  function new(string name = "stream_seq_item");
    super.new(name);
  endfunction : new

  virtual function void do_copy(uvm_object rhs);
    stream_seq_item rhs_item;
    super.do_copy(rhs);
    if (!$cast(rhs_item, rhs)) begin
      `uvm_fatal("ITEM_CAST", "Failed to cast rhs in do_copy")
    end
    data        = rhs_item.data;
    idle_cycles = rhs_item.idle_cycles;
    err         = rhs_item.err;
    port_id     = rhs_item.port_id;
  endfunction : do_copy

  virtual function bit do_compare(uvm_object rhs, uvm_comparer comparer);
    stream_seq_item rhs_item;
    if (!$cast(rhs_item, rhs)) begin
      return 1'b0;
    end
    return super.do_compare(rhs, comparer) &&
           (data === rhs_item.data) &&
           (err === rhs_item.err);
  endfunction : do_compare

  virtual function string convert2string();
    return $sformatf("port=%0d data=0x%016h err=%0b idle=%0d",
                     port_id, data, err, idle_cycles);
  endfunction : convert2string
endclass : stream_seq_item

`endif // STREAM_SEQ_ITEM_SVH
```

### 2.3. Драйвер с поддержкой `reset_on_the_fly` и режима Slave-Responder (`<iface>_driver.svh`)

```systemverilog
`ifndef STREAM_DRIVER_SVH
`define STREAM_DRIVER_SVH

class stream_driver extends uvm_driver #(stream_seq_item);
  `uvm_component_utils(stream_driver)

  stream_cfg                   cfg;
  virtual stream_if.mst_drv_mp mst_vif;
  virtual stream_if.slv_drv_mp slv_vif;

  function new(string name = "stream_driver", uvm_component parent = null);
    super.new(name, parent);
  endfunction : new

  virtual function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    if (!uvm_config_db#(stream_cfg)::get(this, "", "cfg", cfg)) begin
      `uvm_fatal("DRV_NOCFG", "Missing stream_cfg in config_db")
    end
    mst_vif = cfg.vif;
    slv_vif = cfg.vif;
  endfunction : build_phase

  virtual task run_phase(uvm_phase phase);
    if (cfg.is_master) begin
      run_master();
    end
    else begin
      run_slave_responder();
    end
  endtask : run_phase

  virtual task run_master();
    mst_vif.valid <= 1'b0;
    mst_vif.data  <= '0;
    forever begin
      @(posedge mst_vif.clk);
      if (!mst_vif.rst_n) begin
        mst_vif.valid <= 1'b0;
        continue;
      end
      seq_item_port.get_next_item(req);
      fork
        begin
          @(negedge mst_vif.rst_n);
          mst_vif.valid <= 1'b0;
          `uvm_info("DRV_RST", "Aborted active transfer on reset", UVM_MEDIUM)
        end
        begin
          repeat (req.idle_cycles) begin
            @(posedge mst_vif.clk);
          end
          mst_vif.valid <= 1'b1;
          mst_vif.data  <= req.data;
          do begin
            @(posedge mst_vif.clk);
          end while (!mst_vif.ready);
          mst_vif.valid <= 1'b0;
        end
      join_any
      disable fork;
      seq_item_port.item_done();
    end
  endtask : run_master

  virtual task run_slave_responder();
    int unsigned bp_cnt;
    slv_vif.ready <= 1'b0;
    forever begin
      @(posedge slv_vif.clk);
      if (!slv_vif.rst_n) begin
        slv_vif.ready <= 1'b0;
        bp_cnt = 0;
      end
      else if (cfg.bp_max_wait == 0) begin
        slv_vif.ready <= 1'b1;
      end
      else begin
        bp_cnt = $urandom_range(0, cfg.bp_max_wait);
        if (bp_cnt > 0) begin
          slv_vif.ready <= 1'b0;
          repeat (bp_cnt) begin
            @(posedge slv_vif.clk);
            if (!slv_vif.rst_n) begin
              break;
            end
          end
        end
        slv_vif.ready <= slv_vif.rst_n;
      end
    end
  endtask : run_slave_responder
endclass : stream_driver

`endif // STREAM_DRIVER_SVH
```

#### Граница item'а для потактных directed-проверок

Потоковый драйвер выше держит `valid` до `ready`, поэтому границы item'а ему не нужны. Для блока, где тест читает выход сразу после `seq.start()` и сверяет точное число тактов (латентность, граница длительности импульса), `@(drv_cb)` после cb-драйва **не** является моментом, когда item сэмплирован: `clocking block output #1ns` применяет значение на следующем clocking-событии, поэтому `item_done()` уходит на такт раньше сэмплирования. Входы пишите сырыми присваиваниями и закрывайте такт явно:

```systemverilog
virtual task drive_cycle(item_t item);
  if (item.off_edge) begin
    @(negedge drv_vif.clk);      // смена в середине такта, за полпериода до фронта
  end
  drv_vif.reset   = item.reset;  // начало такта: значения стабильны до следующего фронта
  drv_vif.payload = item.payload;
  @(posedge drv_vif.clk);        // этот фронт их и сэмплирует
  #1ns;                          // выйти из дельты: DUT уже обновил регистры (NBA)
endtask
```

Item закрывается ровно одним фронтом, поэтому `item_done()` и `check_*` в тесте видят результат этого такта. Монитору нужен такой же `#1ns` после `@(mon_vif.mon_cb)` перед сырым чтением выхода — тогда `*_post` не зависит от того, в какой области разрешилось clocking-событие, а preponed-сэмплы `mon_cb` остаются значениями до фронта.

### 2.4. Монитор со сводкой в `check_phase` и Scoreboard с защитой `SCB_EMPTY`

- В **мониторе** (`<iface>_monitor.svh`) сэмплируйте строго `mon_vif.mon_cb.<sig>` при `mon_vif.rst_n === 1'b1`, считайте `tx_cnt`, `err_cnt`, `reset_abort_cnt` и печатайте однострочный итог в `check_phase` на `UVM_LOW`:
  ```systemverilog
  virtual function void check_phase(uvm_phase phase);
    super.check_phase(phase);
    `uvm_info("MON_SUMMARY",
              $sformatf("port=%0d accepted=%0d errors=%0d resets=%0d",
                        cfg.port_id, tx_cnt, err_cnt, reset_abort_cnt),
              UVM_LOW)
  endfunction : check_phase
  ```
- В **Scoreboard** (`env/<dut>_scoreboard.svh`):
  - Используйте `` `uvm_analysis_imp_decl(_exp) `` и `` `uvm_analysis_imp_decl(_act) `` (клонируя входные объекты через `$cast(cloned, item.clone())`).
  - Реализуйте `virtual function void on_reset(string reason);` для очистки очередей ожидаемых элементов при `reset_on_the_fly`.
  - В `check_phase` проверяйте оба условия:
    1) `!allow_empty_run && (checked_count() == 0 || checked_count() < expected_transactions)` -> `` `uvm_error("SCB_EMPTY", ...) ``;
    2) непустые очереди ожиданий на конец теста -> `` `uvm_error("SCB_LEAK", ...) ``.

### 2.5. Базовый тест (`tests/<dut>_base_test.svh`), шапка тестов (`tests/<dut>_tests.svh`) и шапка пакета (`pkg/<dut>_tb_pkg.sv`)

- В `sequences/` размещайте пару файлов: `sequences/<dut>_base_seq.svh` (базовый класс последовательности) и `sequences/<dut>_seq_lib.svh` (конкретные сценарии).
- В начале `tests/<dut>_tests.svh` приводите краткий комментарий с перечнем доступных целей `+UVM_TESTNAME=<class_name>` и их назначением.
- `tests/<dut>_base_test.svh` — строго `virtual class <dut>_base_test extends uvm_test;` **без** макроса фабрики:
  - объявляет `pure virtual task run_scenario();`;
  - в `run_phase`: `phase.raise_objection(this); run_scenario(); repeat (drain_cycles) begin @(posedge clk); end phase.drop_objection(this);`;
  - в `report_phase` проверяет `uvm_report_server` совместимо с UVM 1.1d и UVM 1.2:
    ```systemverilog
    uvm_report_server srv;
    int               err_cnt;
    `ifdef UVM_POST_VERSION_1_1
      begin
        uvm_coreservice_t cs;
        cs  = uvm_coreservice_t::get();
        srv = cs.get_report_server();
      end
    `else
      srv = uvm_report_server::get_server();
    `endif // UVM_POST_VERSION_1_1
    err_cnt = srv.get_severity_count(UVM_ERROR) + srv.get_severity_count(UVM_FATAL);
    ```
- В начале `pkg/<dut>_tb_pkg.sv` обязательно размещайте комментарий с точным порядком компиляции под QuestaSim `vlog`:
  ```systemverilog
  // ===========================================================================
  // QuestaSim 2021.1+ vlog compilation order:
  //   1. vlog -sv -work work <rtl_sources>
  //   2. vlog -sv -work work interfaces/<iface>_if.sv interfaces/<iface>_sva.sv
  //   3. vlog -sv -work work -L mtiUvm +incdir+agents/<iface>_agent +incdir+env +incdir+sequences +incdir+tests pkg/<dut>_tb_pkg.sv
  //   4. vlog -sv -work work -L mtiUvm tb_top.sv
  //   5. vsim -c -voptargs=+acc -L mtiUvm work.tb_top +UVM_TESTNAME=<dut>_random_test -do "run -all; quit -f"
  // ===========================================================================
  ```
- В `tb_top.sv` управляемый сброс объединяется комбинаторно без `force`:
  `always_comb begin rst_n = rst_seq_n & ~s_vif.reset_req; end`

---

## 3. Покрытие параметризуемого блока (covergroup-коллектор)

Нужен, когда блок параметризуется на элборации (делитель, интервал, глубина) и покрытие должно что-то доказывать, а не просто набирать бины. Дефект измерения хуже пустого coverpoint'а: бин «набран», отчёт зелёный, а означает он не то, что написано в комментарии.

### 3.1. Что и как считать

- **Период/интервал между событиями** — расстояние в тактах, ВКЛЮЧАЯ такт события: счётчик инкрементируется каждый такт, на такте события читается и обнуляется. Инкремент только в ветке «события нет» даёт `period - 1` (период 3 попадает в бин «2») и `0` при периоде 1.
- **Латентность** определена только для ПЕРВОГО события серии (длина серии разрешения к моменту события). У второго и последующих её нет: `enable_run` там растёт (3, 6, 9, 12…), и бин «6..64» заполняется длиной серии, а не латентностью.
- **Фаза** (такты с перезапуска счётчика DUT: событие / снятие разрешения / сброс) семплируется каждый такт — единственная величина, которая набирается внутри одного прогона. Бины грубые: `0`, `1`, `2–4`, `5–16`, `17–64`, `65–1024`, `>1024`; бин `0` не забывать — он соответствует такту перезапуска.

### 3.2. Бины

- **Ноль/«события нет» не должен быть бином coverpoint'а события**: он составляет ~99% сэмплов (17 из 21 в реальном отчёте) и делает процент бессмысленным. Гейт: `coverpoint s_interval iff (s_has_interval)` и `coverpoint s_latency iff (s_first_tick)`.
- **Абсолютные диапазоны на параметре, фиксированном при элборации, — конфигурационное покрытие:** за прогон достижимо одно значение, верхние полосы закрывает только сборка, где параметр до них доходит, а `doit coverage` сливает тесты ОДНОЙ сборки и больше ничего. Проверять это в раннере обязательно: `COVERAGE_DIR = BUILD_DIR / "coverage"`, а `BUILD_DIR` включает имя сборки — межсборочного мержа по умолчанию нет, и без отдельной задачи это навсегда дырка, а не «доберётся потом». Если свод нужен, его добавляет движок (`coverage_merge_all`): входы — только `<block>_merged.ucdb` каждой сборки (сырые UCDB тестов дали бы двойной счёт), выход — `build/<block>/coverage_all/`, то есть **вне** каталогов сборок, иначе `glob("*.ucdb")` следующего мержа возьмёт свод за вход; корневой раннер вызывает задачу по одной на блок с `cfg=<default_build>`. Свод складывает бины только у одинакового типа covergroup: у параметризованного класса каждая сборка даёт отдельную запись с тем же именем, и total становится средним — проверять по §3.4, прежде чем объявлять дырку «закрытой сводом». Внутрипрогонное доказательство свойства — относительный класс: `equal` (значение == параметр сборки), `longer` (законен: пауза разрешения растягивает интервал — это и есть «полный интервал после повторного включения»), `shorter` → `illegal_bins` (по построению невозможно: счётчик перезапускается на событии). У латентности первого события отклонений нет вообще → оба края `illegal_bins`, остаётся один законный бин `equal` и 100% там, где он семплируется.
- **Бин — константное выражение (IEEE 1800 §19.5), параметризовать его от рантайм-значения нельзя:** `bins b = {[0:s_divider]}` внутри covergroup — ошибка компиляции, а не «плохой стиль». Обход через параметризацию самого класса (`class cov #(int DIV)`) на элборации не годится: ломает схему «одна скомпилированная библиотека на все `vsim -g`», требует специализации на каждую сборку и не выражает `DIV <= 0` в диапазонах бинов. Правильный ход — считать класс в `write()` и сэмплировать готовое значение: бины остаются константными, смысл — относительно делителя.
- **Кросс конфигурации с абсолютной осью читается только в своде по сборкам:** внутри одной сборки значение параметра одно, поэтому `cross cp_divider, cp_phase` без `ignore_bins` добавляет десятки заведомо мёртвых комбинаций в метрику каждой сборки. Недостижимые пары объявлять селекторами `ignore_bins x = binsof(cp_divider.div_1) && (binsof(cp_phase.phase_2_4) || …)`; `binsof` по default-бину тоже допустим, если default-значение вне плана.
- Относительный класс считайте **в `write()`** и передавайте в `sample()` готовым `int`: coverpoint остаётся декларативным, lint и чтение не страдают.
- Не поднимайте процент весами: `option.weight = 0` прячет сигнал, `ignore_bins` скрывает провал. `illegal_bins` — единственная форма, которая и не тянет процент, и говорит правду.
- Кросс с coverpoint'ом конфигурации (`cross cp_divider, cp_interval_rel`) — это и есть «период соответствует сборке» в merged-отчёте.
- Пустой coverpoint при наличии стимула = дефект измерения; пустой при отсутствии стимула = дыра плана. Различать в отчёте: два события, разделённые сбросом, не дают ни одного интервала — это стимул, а не коллектор, и это честно называется вслух.

### 3.3. Проверка без симулятора (обязательно)

1. Python-зеркало коллектора на 10–20 строк: те же счётчики и те же ветки `write()`; вход — реальные списки item'ов directed-тестов (их уже строит behavioral-контур из `references/repo_owned_bench_checks.md` §6).
2. Assert точных ожиданий: `interval_rel == [0,0,0,0]`, `latency_rel == [0]`, ни одного `illegal`, ожидаемые фазовые бины. Ловит и off-by-one, и неверную РУЧНУЮ догадку о номере интервала — реальный случай: `longer` появился на 10-м интервале, а не на 12-м, и правилось ожидание, а не код.
3. Сверка с отчётом раннера: `build/<block>/<build>/coverage/<test>.rpt`, строки `bin <имя> <hits> ... Covered|ZERO`; `<block>_merged.rpt` в том же каталоге — это мерж тестов ОДНОЙ сборки, а не «по сборкам»; свод по конфигурациям (если раннер его умеет) лежит в `build/<block>/coverage_all/<block>_all_cfg.rpt`.
4. Синтаксис и семантику кросса проверять без лицензии двумя парсерами: изолированный модуль с тем же `cross`/`ignore_bins`/`binsof` (без UVM) через `pyslang.ast.Compilation` — ожидается 0 диагностик, и `verible-verilog-syntax <probe>.sv` — exit 0. Это ловит и опечатку в имени бина, и неприемлемый для тула селектор до того, как `vlog` увидит пакет.
5. Прогон самого мержа без QuestaSim: подменить `vcover` скриптом-заглушкой (`merge -out <dir>` создаёт каталог и манифест входов, `report -output` пишет `.rpt` со строкой `total coverage`, `report -html` — `index.html`) и выставить `VCOVER_BIN`. Заглушку держать в каталоге с `exec` (`/tmp` в песочнице `noexec`), стенд-дерево — во временном `BUILD_DIR` вида `<tmp>/build/<block>/<cfg>`. **Никогда не запускать реальный `doit coverage` там, где `vcover` не установлен:** `merge_coverage` удаляет старый `<block>_merged.ucdb` ДО вызова vcover, и прогон «просто проверить» стирает уже собранное покрытие пользователя.
6. Оркестрацию раннера (какие задачи и с каким `cfg` вызываются) проверять без побочных эффектов: импортировать корневой `dodo.py` через `importlib.util.spec_from_file_location`, подменить `run_block_stage` заглушкой-регистратором и вызвать `run_coverage(...)` — список вызовов и счётчики skipped/failed видны, диск не тронут.

### 3.4. Мерж покрытия между сборками и различимость записей

`vcover merge` объединяет элементы по **типу covergroup**, а имя экземпляра решает, сольются ли записи внутри одного типа:

| Как заданы сборки | Класс покрытия | Что в сводном UCDB |
|---|---|---|
| `vsim -g` (generics), стенд компилируется один раз | непараметризованный | 1 covergroup, счётчики сложены |
| `+define+` (`tb_defines`), пакет перекомпилируется | параметризованный `#(DW, AW)` | N covergroups с одинаковым именем, total = среднее |

Причина: в каноническое имя типа входит специализация объемлющего класса, а хвост вида `<класс>__1` — внутренний индекс манглирования, локальный для каждой библиотеки, поэтому во всех сборках он одинаков и маскирует различие. Имя типа — имя объявления, из SV его не задать; `option.name` (IEEE 1800 §19.10, опция уровня covergroup, строка) задаёт только имя экземпляра и вычисляется в момент `new()`. Предпочтительная форма — аргумент конструктора covergroup: имя вычисляется ровно при создании, поле класса и порядок его инициализации не участвуют.

```systemverilog
covergroup cg_x(string o_name) with function
    sample(logic s_a, int unsigned s_b);
    option.per_instance = 1;
    option.name         = o_name;
    ...
endgroup : cg_x

cg_x = new($sformatf("cg_x_dw%0d_aw%0d", DATA_WIDTH, WORD_ADDR_WIDTH));
```

`with function` переносится на следующую строку: иначе аргументы `sample()` уезжают за 120 символов. Вариант с полем класса (`option.name = cg_inst_name;`, поле заполняется до `new()`) работает так же, но зависит от порядка инициализации.

Имя стройте от параметризации сборки: `$sformatf("cg_x_dw%0d_aw%0d", DATA_WIDTH, WORD_ADDR_WIDTH)`. Если нужной величины в классе покрытия нет (глубина), её либо добавляют параметром — правится env и `typedef` — либо переносят `new()` в `build_phase` после `config_db::get` и берут из cfg (повторно `new()` не вызывать). Различимыми станут строки `Covergroup instance` в `.rpt` и записи в HTML; имя типа в строке `TYPE` останется `cg_x` — это имя объявления. `-cvgperinstance` задачу не решает: пер-инстансные данные он сохраняет, но имена экземпляров по умолчанию всё равно совпадают.

**Цена зависит от стенда.** В параметризованном стенде (сборки через `tb_defines`) агрегации бинов нет и без `option.name`: каждая сборка — уже отдельный тип, поэтому опция даёт только читаемость, проценты и total не меняются, а `coverage_merge_all` для такого блока и раньше давал среднее по сборкам, а не союз. В непараметризованном (`vsim -g`, один тип на все сборки) `option.name` по сборкам вводить нельзя без проверки: мерж там держится на совпадении имени экземпляра, и переименование разводит записи.

**Диагностика по готовым артефактам, до любых правок:**

- `grep -nE "Covergroups|^ TYPE" build/<block>/coverage_all/<block>_all_cfg.rpt` — строка `Covergroups N` и N строк `TYPE`; одинаковый текст `TYPE` при N > 1 и есть неразличимые сборки.
- Проценты N записей сверять с `<block>_merged.rpt` каждой сборки: совпадение 1:1 доказывает, какая запись какой сборке соответствует (порядок совпадает с порядком входов мержа, но это не контракт).
- `Covergroup Bins` в своде: `всего = N × bins_per_build`, `покрыто = сумма покрытых` — сумма по типам, а не объединение; total = среднее N процентов (weight=1 у каждого). Если арифметика сходится, мержа бинов не было.
- `files/du.js` в HTML-отчёте: один DU у пакета и `"g":[N,...]` — разделение на уровне типов covergroup, а не design unit'ов; `files/c1.js` содержит по `cvg`-записи на экземпляр.

**Альтернатива без переименования экземпляров — атрибут TESTNAME** (складывание бинов по-прежнему определяется типом; в параметризованном стенде союза бинов он тоже не даёт):

- `coverage save -onexit … -testname <сборка>_<тест> <file>.ucdb`: по умолчанию имя теста берётся из имени файла UCDB (в раннере — просто имя теста), поэтому один и тот же тест в двух сборках даёт одинаковые записи. Допустимы только `[A-Za-z0-9_]`.
- `vcover merge -testassociated` на **каждом** уровне: обычный мерж тест-данные не сохраняет, и промежуточный пер-сборочный мерж иначе обнулит атрибуцию до сводного.
- Одинаковые имена тестов во входах мержа дают `vcover-6854 Multiple test data records with the same name` — имя обязано включать сборку.
- Разбор по сборке: `vcover report -details -testextract <имя_теста> <merged.ucdb>` — только текст/XML, HTML не поддерживается; `-testhitdata[All]` (колонка «какой тест попал в бин») требует `-details` и test-associated мержа и есть не во всех версиях — проверять на своей.

Правило выбора: изолированный процент по сборке → `option.name`; «кто закрыл бин» при уже объединённых бинах → TESTNAME. Оба сразу несовместимы.

Хранение per-seed покрытия, накопление между прогонами и ранжирование зёрен (`vcover ranktest`/`testnames`): навык `verification-harness-audit`, `references/coverage-per-seed.md`. Настоящий союз бинов по сборкам возможен только при одном типе covergroup во всех сборках (непараметризованный класс покрытия), а не переименованием экземпляров.

**Оправдан ли межсборочный мерж вообще.** Только если достижимые бины сборок РАЗЛИЧАЮТСЯ: у блока-делителя бины `div_50000` / `phase_gt_1k` набираются лишь на своих делителях, и без свода цель не закрыть. Если одна сборка покрывает все бины — проверять по её `<block>_merged.rpt` (100%, например 21/21 при относительной модели) — свод не добавляет ни одного бина: его total есть среднее по сборкам, а достижимые, но не закрытые тестами бины малых сборок и структурная недостижимость (при `DEPTH_WORDS = 2` бин «средний адрес» невозможен) исчезают из вида. Sign-off функционального покрытия ведётся по сборке; свод — справочный артефакт.

**Если союз бинов действительно нужен, параметризацию убирают не у subscriber'а.** `uvm_subscriber #(<item> #(DW, AW))` не позволяет объявить класс без параметров: тип item задан специализацией. Два пути: (а) заменить параметры класса на package-константы (правятся класс, env, `typedef`; type-safety сохраняется, но мерж не гарантирован — тип базового класса всё ещё различается по сборкам, нужен эксперимент на двух сборках); (б) вынести covergroup в непараметризованный holder-класс (covergroup уже сэмплирует только `logic/int/bit`, ширины ему не нужны; TLM не меняется, тип без параметров гарантирован). Оба пути дают одну запись на все сборки — per-build различимость исчезает, поэтому как замена per-build покрытию это ухудшение.

### 3.5. Переходное самплирование, `clear` после reset и достижимость кросса

- `sig !== prev` с `prev`, инициализированным уровнем сброса/idle и обновляемым каждый такт (в том числе под reset), пропускает значение, равное стартовому: первый принятый `0` и повтор одного и того же слова не дают изменения. Переинициализация `prev` на reset не лечит — после снятия reset сигнал держит `0` до приёма первого слова (цикл `3 × DATA_WIDTH` стробов), и бин `zero` ложно закрывается в любом тесте. Классы слов/транзакций сэмплируйте по событию приёма: предиктор выставляет `update_event` на завершении цикла, scoreboard публикует наблюдаемое слово через `uvm_analysis_port`, покрытие сэмплирует один раз на принятое слово.
- Флаг, который обнуляется только по reset (липкий `internal_error`), под гардом `if (reset !== 1'b1)` не даёт перехода `1→0`: `prev` в тактах reset уже обнулён, а семпл пропущен — бин `clear` навсегда ZERO даже после успешного negative-теста. Проверяйте переход вне reset-гарда и нормализуйте 4-состояние в `bit` (`(sig === 1'b1) != prev`), чтобы `clear` закрывался ровно на восстановлении.
- Перед `cross` по бинарным coverpoint'ам выпишите достижимые комбинации из FSM/спеки: каждый coverpoint может быть 100% сам по себе, а одна пара — не существовать ни в одном состоянии (например, фаза `load` и уровень, который бывает только в фазе `read`). Такая пара — вечная дырка в кросе; `ignore_bins` по обеим осям с комментарием, почему комбинация структурно невозможна, и проверка, что оставшиеся бины реально достигнуты регрессом.
- `with function sample(...)` (включая enum-аргументы, QuestaSim 2024.1) предпочтительнее полей `sampled_*`: `sample(args)` атомарен, класс не тащит промежуточные поля и их инициализацию, устаревшее значение не переживает вызов. Аргумент конструктора для `option.name` совмещается: `covergroup cg_x(string o_name) with function sample(...)`.
