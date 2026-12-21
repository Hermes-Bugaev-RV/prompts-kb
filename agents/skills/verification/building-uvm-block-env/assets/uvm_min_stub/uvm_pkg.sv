// Minimal uvm_pkg stub for static checking of a block bench (pyslang 12.x).
// Scope: the API surface a single-interface block bench actually touches — objects,
// components, phases, config_db, analysis/TLM ports, sequences, sequencer, driver,
// report server. NOT a simulator substitute: every body is empty.
//
// Verified: compiling a crc32-style bench (interface + env pkg + tests pkg + tb_top)
// against this stub yields pyslang `problems=0` once the bench's own errors are fixed.
// When a diagnostic names a UVM member, the member belongs here — extend it instead of
// weakening the check. A diagnostic that points into the bench files is a real defect.
`ifndef UVM_MIN_STUB_PKG
`define UVM_MIN_STUB_PKG

`include "uvm_macros.svh"

`timescale 1ns/1ps

package uvm_pkg;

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

    function automatic void uvm_report_info(string id, string message, int verbosity = UVM_MEDIUM);
    endfunction

    function automatic void uvm_report_error(string id, string message, int verbosity = UVM_NONE);
    endfunction

    function automatic void uvm_report_fatal(string id, string message, int verbosity = UVM_NONE);
    endfunction

    typedef class uvm_component;
    typedef class uvm_phase;
    typedef class uvm_object;

    class uvm_object;
        local string m_name;

        function new(string name = "");
            m_name = name;
        endfunction

        virtual function string get_name();
            return m_name;
        endfunction

        virtual function string get_full_name();
            return m_name;
        endfunction

        virtual function string get_type_name();
            return "uvm_object";
        endfunction

        virtual function uvm_object clone();
            return null;
        endfunction

        virtual function void copy(uvm_object rhs);
        endfunction

        virtual function bit compare(uvm_object rhs);
            return 1'b1;
        endfunction

        virtual function string convert2string();
            return "";
        endfunction

        virtual function string sprint();
            return convert2string();
        endfunction

        virtual function void print();
        endfunction
    endclass

    class uvm_object_registry #(type T = uvm_object, string Tname = "<unknown>");
        typedef uvm_object_registry #(T, Tname) this_type;

        static function this_type get();
            this_type inst;
            inst = new();
            return inst;
        endfunction

        // Objects take a name only — `type_id::create("model")` must stay legal
        static function T create(string name = "", uvm_component parent = null, string contxt = "");
            T obj;
            obj = new(name);
            return obj;
        endfunction

        virtual function string get_type_name();
            return Tname;
        endfunction
    endclass

    class uvm_component_registry #(type T = uvm_component, string Tname = "<unknown>");
        typedef uvm_component_registry #(T, Tname) this_type;

        static function this_type get();
            this_type inst;
            inst = new();
            return inst;
        endfunction

        static function T create(string name, uvm_component parent, string contxt = "");
            T obj;
            obj = new(name, parent);
            return obj;
        endfunction

        virtual function string get_type_name();
            return Tname;
        endfunction
    endclass

    class uvm_phase;
        virtual function void raise_objection(uvm_object obj, string description = "", int count = 1);
        endfunction

        virtual function void drop_objection(uvm_object obj, string description = "", int count = 1);
        endfunction

        virtual function void set_drain_time(uvm_object obj, time drain);
        endfunction
    endclass

    class uvm_component extends uvm_object;
        function new(string name = "", uvm_component parent = null);
            super.new(name);
        endfunction

        virtual function void build_phase(uvm_phase phase);
        endfunction

        virtual function void connect_phase(uvm_phase phase);
        endfunction

        virtual function void end_of_elaboration_phase(uvm_phase phase);
        endfunction

        virtual task run_phase(uvm_phase phase);
        endtask

        virtual function void extract_phase(uvm_phase phase);
        endfunction

        virtual function void check_phase(uvm_phase phase);
        endfunction

        virtual function void report_phase(uvm_phase phase);
        endfunction

        virtual function void final_phase(uvm_phase phase);
        endfunction

        // Bench helpers print the component tree in report_phase
        virtual function void get_children(ref uvm_component children[$]);
        endfunction
    endclass

    class uvm_config_db #(type T = int);
        static function void set(uvm_component cntxt, string inst_name, string field_name, T value);
        endfunction

        static function bit get(uvm_component cntxt, string inst_name, string field_name, inout T value);
            return 1'b1;
        endfunction
    endclass

    class uvm_port_base #(type T = uvm_object) extends uvm_component;
        function new(string name = "", uvm_component parent = null);
            super.new(name, parent);
        endfunction

        virtual function void connect(uvm_port_base #(T) provider);
        endfunction
    endclass

    class uvm_analysis_port #(type T = uvm_object) extends uvm_port_base #(T);
        function new(string name = "", uvm_component parent = null);
            super.new(name, parent);
        endfunction

        virtual function void write(T t);
        endfunction
    endclass

    class uvm_analysis_export #(type T = uvm_object) extends uvm_port_base #(T);
        function new(string name = "", uvm_component parent = null);
            super.new(name, parent);
        endfunction

        virtual function void write(T t);
        endfunction
    endclass

    class uvm_analysis_imp #(type T = uvm_object, type IMP = uvm_component) extends uvm_port_base #(T);
        IMP m_imp;

        function new(string name = "", IMP imp = null);
            super.new(name, imp);
            m_imp = imp;
        endfunction

        virtual function void write(T t);
            m_imp.write(t);
        endfunction
    endclass

    // Must stay `virtual class`: it declares write() pure virtual
    virtual class uvm_subscriber #(type T = uvm_object) extends uvm_component;
        typedef uvm_subscriber #(T) this_type;
        uvm_analysis_imp #(T, this_type) analysis_export;

        function new(string name = "", uvm_component parent = null);
            super.new(name, parent);
            analysis_export = new("analysis_export", this);
        endfunction

        pure virtual function void write(T t);
    endclass

    class uvm_sequence_item extends uvm_object;
        function new(string name = "");
            super.new(name);
        endfunction
    endclass

    class uvm_seq_item_pull_port #(type REQ = uvm_sequence_item, type RSP = REQ) extends uvm_component;
        function new(string name = "", uvm_component parent = null);
            super.new(name, parent);
        endfunction

        virtual task get_next_item(output REQ t);
        endtask

        virtual function void item_done(input RSP item = null);
        endfunction

        // Driver agent wiring: driver.seq_item_port.connect(seqr.seq_item_export)
        virtual function void connect(uvm_component provider);
        endfunction
    endclass

    class uvm_seq_item_pull_imp #(type REQ = uvm_sequence_item, type RSP = REQ, type IMP = uvm_component)
            extends uvm_component;
        function new(string name = "", IMP imp = null);
            super.new(name, imp);
        endfunction
    endclass

    class uvm_sequencer_base extends uvm_component;
        function new(string name = "", uvm_component parent = null);
            super.new(name, parent);
        endfunction
    endclass

    // Needs its own type_id: benches do `typedef uvm_sequencer #(item) my_seqr;
    // my_seqr::type_id::create(...)`
    class uvm_sequencer #(type REQ = uvm_sequence_item, type RSP = REQ) extends uvm_sequencer_base;
        typedef uvm_sequencer #(REQ, RSP) this_type;
        typedef uvm_component_registry #(uvm_sequencer #(REQ, RSP), "uvm_sequencer") type_id;
        uvm_seq_item_pull_imp #(REQ, RSP, this_type) seq_item_export;

        function new(string name = "", uvm_component parent = null);
            super.new(name, parent);
            seq_item_export = new("seq_item_export", this);
        endfunction
    endclass

    class uvm_sequence_base extends uvm_sequence_item;
        function new(string name = "");
            super.new(name);
        endfunction

        virtual task start_item(uvm_sequence_item item, int set_priority = -1,
                                uvm_sequencer #(uvm_sequence_item) sequencer = null);
        endtask

        virtual task finish_item(uvm_sequence_item item, int set_priority = -1);
        endtask

        // Argument type must be the sequencer BASE class, otherwise
        // seq.start(typed_seqr) is a parameterization mismatch
        virtual task start(uvm_sequencer_base sequencer,
                           uvm_sequence_item parent_sequence = null,
                           int this_priority = -1,
                           bit call_pre_post = 1);
        endtask
    endclass

    // Do NOT re-declare start_item/finish_item here with REQ: an override with a
    // narrowed argument type is an error pyslang reports as VirtualArgTypeMismatch
    class uvm_sequence #(type REQ = uvm_sequence_item, type RSP = REQ) extends uvm_sequence_base;
        REQ req;

        function new(string name = "");
            super.new(name);
        endfunction

        virtual task body();
        endtask

        // UVM 1.1d declares send_request as a FUNCTION. A subclass task with the same name is
        // rejected by vlog ("Task ... cannot override function in superclass"), so the stub must
        // carry the member — without it pyslang passes a bench QuestaSim refuses to compile.
        virtual function void send_request(uvm_sequence_base sequence_ptr, uvm_object t,
                                           bit rerandomize = 0);
        endfunction
    endclass

    class uvm_driver #(type REQ = uvm_sequence_item, type RSP = REQ) extends uvm_component;
        uvm_seq_item_pull_port #(REQ, RSP) seq_item_port;
        REQ req;
        RSP rsp;

        function new(string name = "", uvm_component parent = null);
            super.new(name, parent);
            seq_item_port = new("seq_item_port", this);
        endfunction
    endclass

    class uvm_monitor extends uvm_component;
        function new(string name = "", uvm_component parent = null);
            super.new(name, parent);
        endfunction
    endclass

    class uvm_agent extends uvm_component;
        function new(string name = "", uvm_component parent = null);
            super.new(name, parent);
        endfunction
    endclass

    class uvm_scoreboard extends uvm_component;
        function new(string name = "", uvm_component parent = null);
            super.new(name, parent);
        endfunction
    endclass

    class uvm_env extends uvm_component;
        function new(string name = "", uvm_component parent = null);
            super.new(name, parent);
        endfunction
    endclass

    class uvm_test extends uvm_component;
        function new(string name = "", uvm_component parent = null);
            super.new(name, parent);
        endfunction
    endclass

    class uvm_report_server;
        static function uvm_report_server get_server();
            uvm_report_server srv;
            srv = new();
            return srv;
        endfunction

        // Verdict logic compares these against 0 in report_phase
        virtual function int get_severity_count(uvm_severity severity);
            return 0;
        endfunction

        // A bench that installs a custom formatter overrides compose_message, NOT
        // compose_report_message: that one is the 1800.2/UVM 1.2 API and is absent from
        // the 1.1d bundled with Questa. Without these members pyslang rejects every
        // custom report server before the bench's own code is reached.
        virtual function string compose_message(uvm_severity severity, string name, string id,
                                               string message, string filename, int line);
            return "";
        endfunction

        static function void set_server(uvm_report_server server);
        endfunction
    endclass

    // uvm_default_report_server НЕ объявляется: в 1.1d его нет, и заглушка, которая
    // его придумывает, пропускает код, отказывающийся в vlog (vlog-13069).

    task automatic run_test(string test_name = "");
    endtask

endpackage : uvm_pkg

`endif // UVM_MIN_STUB_PKG
