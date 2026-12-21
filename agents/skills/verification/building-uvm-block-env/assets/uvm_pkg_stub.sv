`timescale 1ns/1ps

// =============================================================================
// Minimal UVM 1.2 stub for full static & semantic compilation in pyslang 12.x.
// Used ONLY inside temporary scratch space by validate_uvm_tb.py.
// =============================================================================

`ifndef UVM_MACROS_SVH_STUB
`define UVM_MACROS_SVH_STUB

`define UVM_POST_VERSION_1_1
`define UVM_MAJOR_REV_1
`define UVM_MINOR_REV_2

`define uvm_info(ID, MSG, VERBOSITY) \
  begin \
    if (uvm_report_enabled(VERBOSITY, UVM_INFO, ID)) begin \
      uvm_report_info(ID, MSG, VERBOSITY, `__FILE__, `__LINE__); \
    end \
  end

`define uvm_warning(ID, MSG) \
  begin \
    if (uvm_report_enabled(UVM_NONE, UVM_WARNING, ID)) begin \
      uvm_report_warning(ID, MSG, UVM_NONE, `__FILE__, `__LINE__); \
    end \
  end

`define uvm_error(ID, MSG) \
  begin \
    if (uvm_report_enabled(UVM_NONE, UVM_ERROR, ID)) begin \
      uvm_report_error(ID, MSG, UVM_NONE, `__FILE__, `__LINE__); \
    end \
  end

`define uvm_fatal(ID, MSG) \
  begin \
    if (uvm_report_enabled(UVM_NONE, UVM_FATAL, ID)) begin \
      uvm_report_fatal(ID, MSG, UVM_NONE, `__FILE__, `__LINE__); \
    end \
  end

`define uvm_info_context(ID, MSG, VERBOSITY, RO) \
  begin \
    if (RO.uvm_report_enabled(VERBOSITY, UVM_INFO, ID)) begin \
      RO.uvm_report_info(ID, MSG, VERBOSITY, `__FILE__, `__LINE__); \
    end \
  end

`define uvm_warning_context(ID, MSG, RO) \
  begin \
    if (RO.uvm_report_enabled(UVM_NONE, UVM_WARNING, ID)) begin \
      RO.uvm_report_warning(ID, MSG, UVM_NONE, `__FILE__, `__LINE__); \
    end \
  end

`define uvm_error_context(ID, MSG, RO) \
  begin \
    if (RO.uvm_report_enabled(UVM_NONE, UVM_ERROR, ID)) begin \
      RO.uvm_report_error(ID, MSG, UVM_NONE, `__FILE__, `__LINE__); \
    end \
  end

`define uvm_fatal_context(ID, MSG, RO) \
  begin \
    if (RO.uvm_report_enabled(UVM_NONE, UVM_FATAL, ID)) begin \
      RO.uvm_report_fatal(ID, MSG, UVM_NONE, `__FILE__, `__LINE__); \
    end \
  end

`define uvm_object_utils(T) \
  typedef uvm_object_registry #(T, `"T`") type_id; \
  static function type_id get_type(); \
    return type_id::get(); \
  endfunction \
  virtual function uvm_object create(string name = ""); \
    T tmp; \
    tmp = new(name); \
    return tmp; \
  endfunction \
  virtual function string get_type_name(); \
    return `"T`"; \
  endfunction

`define uvm_object_param_utils(T) \
  typedef uvm_object_registry #(T, "") type_id; \
  static function type_id get_type(); \
    return type_id::get(); \
  endfunction \
  virtual function uvm_object create(string name = ""); \
    T tmp; \
    tmp = new(name); \
    return tmp; \
  endfunction

`define uvm_component_utils(T) \
  typedef uvm_component_registry #(T, `"T`") type_id; \
  static function type_id get_type(); \
    return type_id::get(); \
  endfunction \
  virtual function string get_type_name(); \
    return `"T`"; \
  endfunction

`define uvm_component_param_utils(T) \
  typedef uvm_component_registry #(T, "") type_id; \
  static function type_id get_type(); \
    return type_id::get(); \
  endfunction

`define uvm_declare_p_sequencer(SEQUENCER) \
  SEQUENCER p_sequencer; \
  virtual function void m_set_p_sequencer(); \
    super.m_set_p_sequencer(); \
    if (!$cast(p_sequencer, m_sequencer)) begin \
      `uvm_fatal("DCLPSQ", "Failed to cast m_sequencer to p_sequencer") \
    end \
  endfunction

`define uvm_analysis_imp_decl(SFX) \
  class uvm_analysis_imp``SFX #(type TRANS = uvm_object, type IMP = uvm_component) \
      extends uvm_port_base #(TRANS); \
    local IMP m_imp; \
    function new(string name, IMP imp); \
      super.new(name, imp); \
      m_imp = imp; \
    endfunction \
    virtual function void write(input TRANS t); \
      m_imp.write``SFX(t); \
    endfunction \
  endclass

`define uvm_create(SEQ_OR_ITEM) \
  begin \
    uvm_objectWrapper_create: begin \
      $cast(SEQ_OR_ITEM, create_item(SEQ_OR_ITEM.get_type(), m_sequencer, `"SEQ_OR_ITEM`")); \
    end \
  end

`define uvm_do(SEQ_OR_ITEM) \
  begin \
    start_item(SEQ_OR_ITEM); \
    void'(SEQ_OR_ITEM.randomize()); \
    finish_item(SEQ_OR_ITEM); \
  end

`define uvm_do_with(SEQ_OR_ITEM, CONSTRAINTS) \
  begin \
    start_item(SEQ_OR_ITEM); \
    void'(SEQ_OR_ITEM.randomize() with CONSTRAINTS); \
    finish_item(SEQ_OR_ITEM); \
  end

`endif // UVM_MACROS_SVH_STUB

`ifndef UVM_MACROS_ONLY
`ifndef UVM_PKG_STUB_SV
`define UVM_PKG_STUB_SV

package uvm_pkg;

  typedef logic signed [4095:0] uvm_bitstream_t;
  typedef logic signed [63:0]   uvm_integral_t;

  typedef enum bit {
    UVM_PASSIVE = 1'b0,
    UVM_ACTIVE  = 1'b1
  } uvm_active_passive_enum;

  typedef enum int {
    UVM_NONE   = 0,
    UVM_LOW    = 100,
    UVM_MEDIUM = 200,
    UVM_HIGH   = 300,
    UVM_FULL   = 400,
    UVM_DEBUG  = 500
  } uvm_verbosity;

  typedef enum bit [1:0] {
    UVM_INFO    = 2'b00,
    UVM_WARNING = 2'b01,
    UVM_ERROR   = 2'b10,
    UVM_FATAL   = 2'b11
  } uvm_severity;

  typedef uvm_severity uvm_severity_type;
  typedef int uvm_action;

  parameter uvm_action UVM_NO_ACTION = 'h00;
  parameter uvm_action UVM_DISPLAY   = 'h01;
  parameter uvm_action UVM_LOG       = 'h02;
  parameter uvm_action UVM_COUNT     = 'h04;
  parameter uvm_action UVM_EXIT      = 'h08;
  parameter uvm_action UVM_CALL_HOOK = 'h10;
  parameter uvm_action UVM_STOP      = 'h20;
  parameter uvm_action UVM_RM_RECORD = 'h40;

  typedef enum int {
    UVM_BIN      = 'h01000000,
    UVM_DEC      = 'h02000000,
    UVM_UNSIGNED = 'h03000000,
    UVM_OCT      = 'h05000000,
    UVM_HEX      = 'h06000000,
    UVM_STRING   = 'h07000000,
    UVM_TIME     = 'h08000000,
    UVM_ENUM     = 'h09000000,
    UVM_REAL     = 'h0a000000,
    UVM_NORADIX  = 0
  } uvm_radix_enum;

  function automatic bit uvm_report_enabled(
    int verbosity,
    uvm_severity severity = UVM_INFO,
    string id = ""
  );
    return 1'b1;
  endfunction

  function automatic void uvm_report_info(
    string id,
    string message,
    int verbosity = UVM_MEDIUM,
    string filename = "",
    int line = 0,
    string context_name = "",
    bit report_enabled_checked = 0
  );
  endfunction

  function automatic void uvm_report_warning(
    string id,
    string message,
    int verbosity = UVM_NONE,
    string filename = "",
    int line = 0,
    string context_name = "",
    bit report_enabled_checked = 0
  );
  endfunction

  function automatic void uvm_report_error(
    string id,
    string message,
    int verbosity = UVM_NONE,
    string filename = "",
    int line = 0,
    string context_name = "",
    bit report_enabled_checked = 0
  );
  endfunction

  function automatic void uvm_report_fatal(
    string id,
    string message,
    int verbosity = UVM_NONE,
    string filename = "",
    int line = 0,
    string context_name = "",
    bit report_enabled_checked = 0
  );
  endfunction

  typedef class uvm_object;
  typedef class uvm_component;
  typedef class uvm_object_wrapper;

  virtual class uvm_void;
  endclass

  class uvm_comparer;
    int unsigned show_max = 1;
    int unsigned verbosity = UVM_LOW;
    uvm_severity sev = UVM_INFO;
    int unsigned result = 0;

    virtual function bit compare_field(
      string name,
      uvm_bitstream_t lhs,
      uvm_bitstream_t rhs,
      int size,
      uvm_radix_enum radix = UVM_NORADIX
    );
      return (lhs === rhs);
    endfunction

    virtual function bit compare_field_int(
      string name,
      uvm_integral_t lhs,
      uvm_integral_t rhs,
      int size,
      uvm_radix_enum radix = UVM_NORADIX
    );
      return (lhs === rhs);
    endfunction

    virtual function bit compare_string(string name, string lhs, string rhs);
      return (lhs == rhs);
    endfunction

    virtual function bit compare_object(string name, uvm_object lhs, uvm_object rhs);
      return 1'b1;
    endfunction
  endclass

  class uvm_printer;
    virtual function void print_field(
      string name,
      uvm_bitstream_t value,
      int size,
      uvm_radix_enum radix = UVM_NORADIX,
      byte scope_separator = ".",
      string type_name = ""
    );
    endfunction

    virtual function void print_field_int(
      string name,
      uvm_integral_t value,
      int size,
      uvm_radix_enum radix = UVM_NORADIX,
      byte scope_separator = ".",
      string type_name = ""
    );
    endfunction

    virtual function void print_string(string name, string value, byte scope_separator = ".");
    endfunction

    virtual function void print_generic(
      string name,
      string type_name,
      int size,
      string value,
      byte scope_separator = "."
    );
    endfunction

    virtual function void print_object(string name, uvm_object value, byte scope_separator = ".");
    endfunction
  endclass

  class uvm_packer;
    bit big_endian = 1'b1;
    virtual function void pack_field(uvm_bitstream_t value, int size); endfunction
    virtual function void pack_field_int(uvm_integral_t value, int size); endfunction
    virtual function uvm_bitstream_t unpack_field(int size); return '0; endfunction
    virtual function uvm_integral_t unpack_field_int(int size); return '0; endfunction
  endclass

  class uvm_recorder;
  endclass

  virtual class uvm_object_wrapper;
    virtual function uvm_object create_object(string name = "");
      return null;
    endfunction
    virtual function uvm_component create_component(string name, uvm_component parent);
      return null;
    endfunction
    pure virtual function string get_type_name();
  endclass

  virtual class uvm_object extends uvm_void;
    local string m_leaf_name;

    function new(string name = "");
      m_leaf_name = name;
    endfunction

    virtual function void set_name(string name);
      m_leaf_name = name;
    endfunction

    virtual function string get_name();
      return m_leaf_name;
    endfunction

    virtual function string get_full_name();
      return get_name();
    endfunction

    virtual function string get_type_name();
      return "<unknown>";
    endfunction

    virtual function uvm_object create(string name = "");
      return null;
    endfunction

    virtual function uvm_object clone();
      uvm_object tmp;
      tmp = this.create(get_name());
      if (tmp != null) begin
        tmp.copy(this);
      end
      return tmp;
    endfunction

    virtual function void copy(uvm_object rhs);
      if (rhs != null) begin
        do_copy(rhs);
      end
    endfunction

    virtual function void do_copy(uvm_object rhs);
    endfunction

    virtual function bit compare(uvm_object rhs, uvm_comparer comparer = null);
      return do_compare(rhs, comparer);
    endfunction

    virtual function bit do_compare(uvm_object rhs, uvm_comparer comparer);
      return 1'b1;
    endfunction

    virtual function string convert2string();
      return "";
    endfunction

    virtual function string sprint(uvm_printer printer = null);
      return convert2string();
    endfunction

    virtual function void print(uvm_printer printer = null);
    endfunction

    virtual function void do_print(uvm_printer printer);
    endfunction

    virtual function void do_pack(uvm_packer packer);
    endfunction

    virtual function void do_unpack(uvm_packer packer);
    endfunction

    virtual function void do_record(uvm_recorder recorder);
    endfunction
  endclass

  class uvm_report_server extends uvm_object;
    function new(string name = "uvm_report_server");
      super.new(name);
    endfunction

    static function uvm_report_server get_server();
      uvm_report_server s = new();
      return s;
    endfunction

    virtual function int get_severity_count(uvm_severity severity);
      return 0;
    endfunction

    virtual function int get_id_count(string id);
      return 0;
    endfunction

    virtual function void report_summarize(int file = 0);
    endfunction
  endclass

  class uvm_report_object extends uvm_object;
    function new(string name = "");
      super.new(name);
    endfunction

    virtual function int uvm_report_enabled(
      int verbosity,
      uvm_severity severity = UVM_INFO,
      string id = ""
    );
      return 1;
    endfunction

    virtual function void uvm_report_info(
      string id,
      string message,
      int verbosity = UVM_MEDIUM,
      string filename = "",
      int line = 0,
      string context_name = "",
      bit report_enabled_checked = 0
    );
    endfunction

    virtual function void uvm_report_warning(
      string id,
      string message,
      int verbosity = UVM_NONE,
      string filename = "",
      int line = 0,
      string context_name = "",
      bit report_enabled_checked = 0
    );
    endfunction

    virtual function void uvm_report_error(
      string id,
      string message,
      int verbosity = UVM_NONE,
      string filename = "",
      int line = 0,
      string context_name = "",
      bit report_enabled_checked = 0
    );
    endfunction

    virtual function void uvm_report_fatal(
      string id,
      string message,
      int verbosity = UVM_NONE,
      string filename = "",
      int line = 0,
      string context_name = "",
      bit report_enabled_checked = 0
    );
    endfunction

    virtual function void set_report_verbosity_level(int verbosity_level);
    endfunction

    virtual function void set_report_severity_action(uvm_severity s, uvm_action a);
    endfunction

    virtual function void set_report_id_action(string id, uvm_action a);
    endfunction
  endclass

  class uvm_objection extends uvm_report_object;
    function new(string name = "");
      super.new(name);
    endfunction

    virtual function void raise_objection(
      uvm_object obj = null,
      string description = "",
      int count = 1
    );
    endfunction

    virtual function void drop_objection(
      uvm_object obj = null,
      string description = "",
      int count = 1
    );
    endfunction

    virtual function void set_drain_time(uvm_object obj = null, time drain = 0);
    endfunction

    virtual function int get_objection_count(uvm_object obj = null);
      return 0;
    endfunction

    virtual function void clear(uvm_object obj = null);
    endfunction
  endclass

  class uvm_phase extends uvm_object;
    uvm_objection phase_done;

    function new(string name = "uvm_phase");
      super.new(name);
      phase_done = new("phase_done");
    endfunction

    virtual function uvm_objection get_objection();
      return phase_done;
    endfunction

    virtual function void raise_objection(
      uvm_object obj,
      string description = "",
      int count = 1
    );
    endfunction

    virtual function void drop_objection(
      uvm_object obj,
      string description = "",
      int count = 1
    );
    endfunction
  endclass

  virtual class uvm_component extends uvm_report_object;
    protected uvm_component m_parent;

    function new(string name, uvm_component parent);
      super.new(name);
      m_parent = parent;
    endfunction

    virtual function uvm_component get_parent();
      return m_parent;
    endfunction

    virtual function string get_full_name();
      return get_name();
    endfunction

    virtual function void get_children(ref uvm_component children[$]);
    endfunction

    virtual function uvm_component get_child(string name);
      return null;
    endfunction

    virtual function int get_first_child(ref string name);
      return 0;
    endfunction

    virtual function int get_next_child(ref string name);
      return 0;
    endfunction

    virtual function int get_num_children();
      return 0;
    endfunction

    virtual function uvm_component lookup(string name);
      return null;
    endfunction

    virtual function void set_report_verbosity_level_hier(int verbosity);
    endfunction

    virtual function void set_report_severity_action_hier(uvm_severity s, uvm_action a);
    endfunction

    virtual function void set_report_id_action_hier(string id, uvm_action a);
    endfunction

    virtual function void print_topology(uvm_printer printer = null);
    endfunction

    virtual function void build_phase(uvm_phase phase); endfunction
    virtual function void connect_phase(uvm_phase phase); endfunction
    virtual function void end_of_elaboration_phase(uvm_phase phase); endfunction
    virtual function void start_of_simulation_phase(uvm_phase phase); endfunction
    virtual task run_phase(uvm_phase phase); endtask
    virtual task pre_reset_phase(uvm_phase phase); endtask
    virtual task reset_phase(uvm_phase phase); endtask
    virtual task post_reset_phase(uvm_phase phase); endtask
    virtual task pre_configure_phase(uvm_phase phase); endtask
    virtual task configure_phase(uvm_phase phase); endtask
    virtual task post_configure_phase(uvm_phase phase); endtask
    virtual task pre_main_phase(uvm_phase phase); endtask
    virtual task main_phase(uvm_phase phase); endtask
    virtual task post_main_phase(uvm_phase phase); endtask
    virtual task pre_shutdown_phase(uvm_phase phase); endtask
    virtual task shutdown_phase(uvm_phase phase); endtask
    virtual task post_shutdown_phase(uvm_phase phase); endtask
    virtual function void extract_phase(uvm_phase phase); endfunction
    virtual function void check_phase(uvm_phase phase); endfunction
    virtual function void report_phase(uvm_phase phase); endfunction
    virtual function void final_phase(uvm_phase phase); endfunction
  endclass

  class uvm_root extends uvm_component;
    function new();
      super.new("__top__", null);
    endfunction

    static function uvm_root get();
      uvm_root r = new();
      return r;
    endfunction

    virtual function void set_timeout(time timeout, bit overridable = 1);
    endfunction

    virtual function uvm_component find(string comp_match);
      return null;
    endfunction

    virtual function void find_all(
      string comp_match,
      ref uvm_component comps[$],
      input uvm_component comp = null
    );
    endfunction
  endclass

  const uvm_root uvm_top = uvm_root::get();

  class uvm_coreservice_t;
    static function uvm_coreservice_t get();
      uvm_coreservice_t cs = new();
      return cs;
    endfunction

    virtual function uvm_report_server get_report_server();
      return uvm_report_server::get_server();
    endfunction

    virtual function uvm_root get_root();
      return uvm_root::get();
    endfunction
  endclass

  class uvm_cmdline_processor extends uvm_report_object;
    function new(string name = "");
      super.new(name);
    endfunction

    static function uvm_cmdline_processor get_inst();
      uvm_cmdline_processor p = new("uvm_cmdline_proc");
      return p;
    endfunction

    virtual function int get_arg_value(string match, ref string value);
      return 0;
    endfunction

    virtual function int get_arg_values(string match, ref string values[$]);
      return 0;
    endfunction
  endclass

  class uvm_object_registry #(type T = uvm_object, string Tname = "<unknown>")
      extends uvm_object_wrapper;
    typedef uvm_object_registry #(T, Tname) this_type;

    virtual function string get_type_name();
      return Tname;
    endfunction

    virtual function uvm_object create_object(string name = "");
      T obj;
      obj = new(name);
      return obj;
    endfunction

    static function this_type get();
      this_type inst = new();
      return inst;
    endfunction

    static function T create(
      string name = "",
      uvm_component parent = null,
      string contxt = ""
    );
      T obj;
      obj = new(name);
      return obj;
    endfunction

    static function void set_type_override(
      uvm_object_wrapper override_type,
      bit replace = 1
    );
    endfunction

    static function void set_inst_override(
      uvm_object_wrapper override_type,
      string inst_path,
      uvm_component parent = null
    );
    endfunction
  endclass

  class uvm_component_registry #(type T = uvm_component, string Tname = "<unknown>")
      extends uvm_object_wrapper;
    typedef uvm_component_registry #(T, Tname) this_type;

    virtual function string get_type_name();
      return Tname;
    endfunction

    virtual function uvm_component create_component(string name, uvm_component parent);
      T obj;
      obj = new(name, parent);
      return obj;
    endfunction

    static function this_type get();
      this_type inst = new();
      return inst;
    endfunction

    static function T create(
      string name,
      uvm_component parent,
      string contxt = ""
    );
      T obj;
      obj = new(name, parent);
      return obj;
    endfunction

    static function void set_type_override(
      uvm_object_wrapper override_type,
      bit replace = 1
    );
    endfunction

    static function void set_inst_override(
      uvm_object_wrapper override_type,
      string inst_path,
      uvm_component parent = null
    );
    endfunction
  endclass

  class uvm_config_db #(type T = int);
    static function void set(
      uvm_component cntxt,
      string inst_name,
      string field_name,
      T value
    );
    endfunction

    static function bit get(
      uvm_component cntxt,
      string inst_name,
      string field_name,
      inout T value
    );
      return 1'b1;
    endfunction

    static function bit exists(
      uvm_component cntxt,
      string inst_name,
      string field_name,
      bit spell_chk = 0
    );
      return 1'b1;
    endfunction

    static task wait_modified(
      uvm_component cntxt,
      string inst_name,
      string field_name
    );
    endtask
  endclass

  class uvm_event #(type T = uvm_object) extends uvm_object;
    function new(string name = "");
      super.new(name);
    endfunction
    virtual task wait_trigger(); endtask
    virtual task wait_ptrigger(); endtask
    virtual task wait_trigger_data(output T data); endtask
    virtual function void trigger(T data = null); endfunction
    virtual function void reset(bit wakeup = 0); endfunction
    virtual function bit is_on(); return 1'b0; endfunction
  endclass

  class uvm_barrier extends uvm_object;
    function new(string name = "", int threshold = 0);
      super.new(name);
    endfunction
    virtual task wait_for(); endtask
    virtual function void reset(bit wakeup = 1); endfunction
    virtual function void set_threshold(int threshold); endfunction
  endclass

  class uvm_port_base #(type T = uvm_object) extends uvm_component;
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction

    virtual function void connect(uvm_port_base #(T) provider);
    endfunction
  endclass

  class uvm_analysis_port #(type T = uvm_object) extends uvm_port_base #(T);
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction

    virtual function void write(input T t);
    endfunction
  endclass

  class uvm_analysis_export #(type T = uvm_object) extends uvm_port_base #(T);
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction

    virtual function void write(input T t);
    endfunction
  endclass

  class uvm_analysis_imp #(type T = uvm_object, type IMP = uvm_component)
      extends uvm_port_base #(T);
    local IMP m_imp;

    function new(string name, IMP imp);
      super.new(name, imp);
      m_imp = imp;
    endfunction

    virtual function void write(input T t);
      m_imp.write(t);
    endfunction
  endclass

  class uvm_tlm_fifo #(type T = uvm_object) extends uvm_component;
    protected T m_q[$];

    function new(string name, uvm_component parent = null, int size = 1);
      super.new(name, parent);
    endfunction

    virtual task put(input T t);
      m_q.push_back(t);
    endtask

    virtual function bit try_put(input T t);
      m_q.push_back(t);
      return 1'b1;
    endfunction

    virtual task get(output T t);
      t = m_q.pop_front();
    endtask

    virtual function bit try_get(output T t);
      if (m_q.size() == 0) begin
        return 1'b0;
      end
      t = m_q.pop_front();
      return 1'b1;
    endfunction

    virtual task peek(output T t);
      t = m_q[0];
    endtask

    virtual function bit try_peek(output T t);
      if (m_q.size() == 0) begin
        return 1'b0;
      end
      t = m_q[0];
      return 1'b1;
    endfunction

    virtual function void flush();
      m_q.delete();
    endfunction

    virtual function int used();
      return m_q.size();
    endfunction

    virtual function bit is_empty();
      return (m_q.size() == 0);
    endfunction

    virtual function bit is_full();
      return 1'b0;
    endfunction

    virtual function int size();
      return 0;
    endfunction
  endclass

  class uvm_tlm_analysis_fifo #(type T = uvm_object) extends uvm_tlm_fifo #(T);
    uvm_analysis_imp #(T, uvm_tlm_analysis_fifo #(T)) analysis_export;

    function new(string name, uvm_component parent = null);
      super.new(name, parent, 0);
      analysis_export = new("analysis_export", this);
    endfunction

    virtual function void write(input T t);
      void'(this.try_put(t));
    endfunction
  endclass

  class uvm_transaction extends uvm_object;
    function new(string name = "", uvm_component initiator = null);
      super.new(name);
    endfunction

    virtual function int get_transaction_id();
      return 0;
    endfunction

    virtual function void set_transaction_id(int id);
    endfunction
  endclass

  typedef class uvm_sequencer_base;
  typedef class uvm_sequence_base;

  class uvm_sequence_item extends uvm_transaction;
    protected uvm_sequencer_base m_sequencer;
    protected uvm_sequence_base  m_parent_sequence;

    function new(string name = "uvm_sequence_item");
      super.new(name);
    endfunction

    virtual function void set_id_info(uvm_sequence_item item);
    endfunction

    virtual function int get_sequence_id();
      return 0;
    endfunction

    virtual function void set_sequencer(uvm_sequencer_base sequencer);
      m_sequencer = sequencer;
      m_set_p_sequencer();
    endfunction

    virtual function uvm_sequencer_base get_sequencer();
      return m_sequencer;
    endfunction

    virtual function void m_set_p_sequencer();
    endfunction
  endclass

  class uvm_sequencer_base extends uvm_component;
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction

    virtual function void stop_sequences();
    endfunction

    virtual task wait_for_grant(
      uvm_sequence_base sequence_ptr,
      int item_priority = -1,
      bit lock_request = 0
    );
    endtask

    virtual function void send_request(
      uvm_sequence_base sequence_ptr,
      uvm_sequence_item t,
      bit rerandomize = 0
    );
    endfunction

    virtual task wait_for_item_done(
      uvm_sequence_base sequence_ptr,
      int transaction_id
    );
    endtask
  endclass

  class uvm_seq_item_port_base #(type REQ = uvm_sequence_item, type RSP = REQ)
      extends uvm_component;
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction

    virtual function void connect(uvm_seq_item_port_base #(REQ, RSP) provider);
    endfunction
  endclass

  class uvm_seq_item_pull_port #(type REQ = uvm_sequence_item, type RSP = REQ)
      extends uvm_seq_item_port_base #(REQ, RSP);
    function new(
      string name,
      uvm_component parent,
      int min_size = 0,
      int max_size = 1
    );
      super.new(name, parent);
    endfunction

    virtual task get_next_item(output REQ t); endtask
    virtual task try_next_item(output REQ t); endtask
    virtual function void item_done(input RSP item = null); endfunction
    virtual task wait_for_sequences(); endtask
    virtual function bit has_do_available(); return 1'b0; endfunction
    virtual task get(output REQ t); endtask
    virtual task peek(output REQ t); endtask
    virtual task put(input RSP t); endtask
    virtual function void put_response(input RSP t); endfunction
  endclass

  class uvm_seq_item_pull_imp #(
    type REQ = uvm_sequence_item,
    type RSP = REQ,
    type IMP = uvm_component
  ) extends uvm_seq_item_port_base #(REQ, RSP);
    function new(string name, IMP imp);
      super.new(name, imp);
    endfunction
  endclass

  class uvm_sequencer #(type REQ = uvm_sequence_item, type RSP = REQ)
      extends uvm_sequencer_base;
    typedef uvm_sequencer #(REQ, RSP) this_type;
    uvm_seq_item_pull_imp #(REQ, RSP, this_type) seq_item_export;
    uvm_analysis_export #(RSP) rsp_export;

    function new(string name, uvm_component parent = null);
      super.new(name, parent);
      seq_item_export = new("seq_item_export", this);
      rsp_export = new("rsp_export", this);
    endfunction
  endclass

  class uvm_sequence_base extends uvm_sequence_item;
    uvm_phase starting_phase;

    function new(string name = "uvm_sequence");
      super.new(name);
    endfunction

    virtual task start(
      uvm_sequencer_base sequencer,
      uvm_sequence_base parent_sequence = null,
      int this_priority = -1,
      bit call_pre_post = 1
    );
    endtask

    virtual task pre_start(); endtask
    virtual task pre_body(); endtask
    virtual task body(); endtask
    virtual task post_body(); endtask
    virtual task post_start(); endtask

    virtual function uvm_sequence_item create_item(
      uvm_object_wrapper type_var,
      uvm_sequencer_base l_sequencer,
      string name
    );
      return null;
    endfunction

    virtual task start_item(
      uvm_sequence_item item,
      int set_priority = -1,
      uvm_sequencer_base sequencer = null
    );
    endtask

    virtual task finish_item(
      uvm_sequence_item item,
      int set_priority = -1
    );
    endtask

    virtual function void set_starting_phase(uvm_phase phase);
      starting_phase = phase;
    endfunction

    virtual function uvm_phase get_starting_phase();
      return starting_phase;
    endfunction

    virtual function void set_automatic_phase_objection(bit value);
    endfunction

    virtual function bit get_automatic_phase_objection();
      return 1'b0;
    endfunction
  endclass

  class uvm_sequence #(type REQ = uvm_sequence_item, type RSP = REQ)
      extends uvm_sequence_base;
    REQ req;
    RSP rsp;

    function new(string name = "uvm_sequence");
      super.new(name);
    endfunction

    virtual task get_response(output RSP response, input int transaction_id = -1);
    endtask

    virtual function void put_response(uvm_sequence_item response_item);
    endfunction
  endclass

  class uvm_driver #(type REQ = uvm_sequence_item, type RSP = REQ)
      extends uvm_component;
    uvm_seq_item_pull_port #(REQ, RSP) seq_item_port;
    uvm_analysis_port #(RSP) rsp_port;
    REQ req;
    RSP rsp;

    function new(string name, uvm_component parent);
      super.new(name, parent);
      seq_item_port = new("seq_item_port", this);
      rsp_port = new("rsp_port", this);
    endfunction
  endclass

  class uvm_monitor extends uvm_component;
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction
  endclass

  class uvm_agent extends uvm_component;
    uvm_active_passive_enum is_active = UVM_ACTIVE;

    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction

    virtual function uvm_active_passive_enum get_is_active();
      return is_active;
    endfunction
  endclass

  class uvm_scoreboard extends uvm_component;
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction
  endclass

  virtual class uvm_subscriber #(type T = uvm_object) extends uvm_component;
    typedef uvm_subscriber #(T) this_type;
    uvm_analysis_imp #(T, this_type) analysis_export;

    function new(string name, uvm_component parent);
      super.new(name, parent);
      analysis_export = new("analysis_export", this);
    endfunction

    pure virtual function void write(T t);
  endclass

  class uvm_env extends uvm_component;
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction
  endclass

  class uvm_test extends uvm_component;
    function new(string name, uvm_component parent);
      super.new(name, parent);
    endfunction
  endclass

  typedef enum int {
    UVM_IS_OK  = 0,
    UVM_NOT_OK = 1,
    UVM_HAS_X  = 2
  } uvm_status_e;

  typedef enum int {
    UVM_FRONTDOOR    = 0,
    UVM_BACKDOOR     = 1,
    UVM_PREDICT      = 2,
    UVM_DEFAULT_PATH = 3
  } uvm_path_e;

  typedef enum int {
    UVM_NO_CHECK = 0,
    UVM_CHECK    = 1
  } uvm_check_e;

  typedef enum int {
    UVM_NO_ENDIAN     = 0,
    UVM_LITTLE_ENDIAN = 1,
    UVM_BIG_ENDIAN    = 2,
    UVM_LITTLE_FIFO   = 3,
    UVM_BIG_FIFO      = 4
  } uvm_endianness_e;

  typedef enum int {
    UVM_READ        = 0,
    UVM_WRITE       = 1,
    UVM_BURST_READ  = 2,
    UVM_BURST_WRITE = 3
  } uvm_access_e;

  typedef enum int {
    UVM_PREDICT_DIRECT = 0,
    UVM_PREDICT_READ   = 1,
    UVM_PREDICT_WRITE  = 2
  } uvm_predict_e;

  typedef logic [63:0] uvm_reg_data_t;
  typedef logic [63:0] uvm_reg_addr_t;
  typedef logic [7:0]  uvm_reg_byte_en_t;

  typedef struct {
    uvm_access_e      kind;
    uvm_reg_addr_t    addr;
    uvm_reg_data_t    data;
    int               n_bits;
    uvm_reg_byte_en_t byte_en;
    uvm_status_e      status;
  } uvm_reg_bus_op;

  typedef class uvm_reg;
  typedef class uvm_reg_block;
  typedef class uvm_reg_map;

  class uvm_reg_field extends uvm_object;
    function new(string name = "uvm_reg_field");
      super.new(name);
    endfunction

    virtual function void configure(
      uvm_reg parent,
      int unsigned size,
      int unsigned lsb_pos,
      string access,
      bit volatile,
      uvm_reg_data_t reset,
      bit has_reset,
      bit is_rand,
      bit individually_accessible
    );
    endfunction

    virtual function void set(uvm_reg_data_t value, string fname = "", int lineno = 0); endfunction
    virtual function uvm_reg_data_t get(string fname = "", int lineno = 0); return '0; endfunction
    virtual function uvm_reg_data_t get_mirrored_value(string fname = "", int lineno = 0); return '0; endfunction
    virtual function uvm_reg_data_t get_reset(string kind = "HARD"); return '0; endfunction
    virtual function bit predict(
      uvm_reg_data_t value,
      uvm_reg_byte_en_t be = -1,
      uvm_predict_e kind = UVM_PREDICT_DIRECT,
      uvm_path_e path = UVM_FRONTDOOR,
      uvm_reg_map map = null
    );
      return 1'b1;
    endfunction
  endclass

  class uvm_reg extends uvm_object;
    function new(string name = "", int unsigned n_bits = 32, int has_coverage = 0);
      super.new(name);
    endfunction

    virtual function void configure(uvm_reg_block blk_parent, uvm_object regfile_parent = null, string hdl_path = "");
    endfunction

    virtual function void build(); endfunction
    virtual function void reset(string kind = "HARD"); endfunction
    virtual function void set(uvm_reg_data_t value, string fname = "", int lineno = 0); endfunction
    virtual function uvm_reg_data_t get(string fname = "", int lineno = 0); return '0; endfunction
    virtual function uvm_reg_data_t get_mirrored_value(string fname = "", int lineno = 0); return '0; endfunction
    virtual function uvm_reg_data_t get_reset(string kind = "HARD"); return '0; endfunction
    virtual function uvm_reg_addr_t get_address(uvm_reg_map map = null); return '0; endfunction
    virtual function void get_fields(ref uvm_reg_field fields[$]); endfunction

    virtual task write(
      output uvm_status_e status,
      input uvm_reg_data_t value,
      input uvm_path_e path = UVM_DEFAULT_PATH,
      input uvm_reg_map map = null,
      input uvm_sequence_base parent = null,
      input int prior = -1,
      input uvm_object extension = null,
      input string fname = "",
      input int lineno = 0
    );
      status = UVM_IS_OK;
    endtask

    virtual task read(
      output uvm_status_e status,
      output uvm_reg_data_t value,
      input uvm_path_e path = UVM_DEFAULT_PATH,
      input uvm_reg_map map = null,
      input uvm_sequence_base parent = null,
      input int prior = -1,
      input uvm_object extension = null,
      input string fname = "",
      input int lineno = 0
    );
      status = UVM_IS_OK;
      value = '0;
    endtask

    virtual task mirror(
      output uvm_status_e status,
      input uvm_check_e check = UVM_NO_CHECK,
      input uvm_path_e path = UVM_DEFAULT_PATH,
      input uvm_reg_map map = null,
      input uvm_sequence_base parent = null,
      input int prior = -1,
      input uvm_object extension = null,
      input string fname = "",
      input int lineno = 0
    );
      status = UVM_IS_OK;
    endtask

    virtual task update(
      output uvm_status_e status,
      input uvm_path_e path = UVM_DEFAULT_PATH,
      input uvm_reg_map map = null,
      input uvm_sequence_base parent = null,
      input int prior = -1,
      input uvm_object extension = null,
      input string fname = "",
      input int lineno = 0
    );
      status = UVM_IS_OK;
    endtask
  endclass

  virtual class uvm_reg_adapter extends uvm_object;
    bit supports_byte_enable;
    bit provides_responses;
    uvm_sequence_base parent_sequence;

    function new(string name = "");
      super.new(name);
    endfunction

    pure virtual function uvm_sequence_item reg2bus(const ref uvm_reg_bus_op rw);
    pure virtual function void bus2reg(uvm_sequence_item bus_item, ref uvm_reg_bus_op rw);
  endclass

  class uvm_reg_map extends uvm_object;
    function new(string name = "uvm_reg_map");
      super.new(name);
    endfunction

    virtual function void add_reg(
      uvm_reg rg,
      uvm_reg_addr_t offset,
      string rights = "RW",
      bit unmapped = 0,
      uvm_object frontdoor = null
    );
    endfunction

    virtual function void set_sequencer(
      uvm_sequencer_base sequencer,
      uvm_reg_adapter adapter = null
    );
    endfunction

    virtual function void set_auto_predict(bit on = 1);
    endfunction

    virtual function void reset(string kind = "HARD");
    endfunction
  endclass

  class uvm_reg_block extends uvm_object;
    uvm_reg_map default_map;

    function new(string name = "", int has_coverage = 0);
      super.new(name);
    endfunction

    virtual function void configure(uvm_reg_block parent = null, string hdl_path = "");
    endfunction

    virtual function uvm_reg_map create_map(
      string name,
      uvm_reg_addr_t base_addr,
      int unsigned n_bytes,
      uvm_endianness_e endian,
      bit byte_addressing = 1
    );
      uvm_reg_map m = new(name);
      return m;
    endfunction

    virtual function void lock_model(); endfunction
    virtual function void reset(string kind = "HARD"); endfunction
    virtual function void get_registers(ref uvm_reg regs[$], input int hier = 1); endfunction
    virtual function uvm_reg get_reg_by_name(string name); return null; endfunction
  endclass

  class uvm_reg_predictor #(type BUSTYPE = uvm_sequence_item) extends uvm_component;
    typedef uvm_reg_predictor #(BUSTYPE) this_type;
    uvm_analysis_imp #(BUSTYPE, this_type) bus_in;
    uvm_reg_map map;
    uvm_reg_adapter adapter;

    function new(string name, uvm_component parent);
      super.new(name, parent);
      bus_in = new("bus_in", this);
    endfunction

    virtual function void write(BUSTYPE tr);
    endfunction
  endclass

  class uvm_reg_hw_reset_seq extends uvm_sequence #(uvm_sequence_item);
    uvm_reg_block model;
    typedef uvm_object_registry #(uvm_reg_hw_reset_seq, "uvm_reg_hw_reset_seq") type_id;
    function new(string name = "uvm_reg_hw_reset_seq");
      super.new(name);
    endfunction
  endclass

  class uvm_reg_bit_bash_seq extends uvm_sequence #(uvm_sequence_item);
    uvm_reg_block model;
    typedef uvm_object_registry #(uvm_reg_bit_bash_seq, "uvm_reg_bit_bash_seq") type_id;
    function new(string name = "uvm_reg_bit_bash_seq");
      super.new(name);
    endfunction
  endclass

  task automatic run_test(string test_name = "");
  endtask

endpackage : uvm_pkg

`endif // UVM_PKG_STUB_SV
`endif // UVM_MACROS_ONLY
