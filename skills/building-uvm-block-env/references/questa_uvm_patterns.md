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
