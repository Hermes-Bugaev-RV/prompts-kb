// Minimal UVM macro set for static (pyslang / Verible) checking of a UVM 1.2 bench
// without QuestaSim. Companion of uvm_pkg.sv in this directory: put both files in one
// scratch include dir and add it to `additionalIncludePaths`.
// Bench-verified against a ucrc32-style block bench: pyslang reported 0 problems.
`ifndef UVM_MIN_STUB_MACROS
`define UVM_MIN_STUB_MACROS

// `uvm_warning is deliberately absent: the TB Verible profile forbids it.
`define uvm_info(ID, MSG, VERBOSITY) \
    begin \
        uvm_report_info(ID, MSG, VERBOSITY); \
    end

`define uvm_error(ID, MSG) \
    begin \
        uvm_report_error(ID, MSG, UVM_NONE); \
    end

`define uvm_fatal(ID, MSG) \
    begin \
        uvm_report_fatal(ID, MSG, UVM_NONE); \
    end

`define uvm_object_utils(T) \
    typedef uvm_object_registry #(T, `"T`") type_id; \
    static function type_id get_type(); \
        return type_id::get(); \
    endfunction \
    virtual function string get_type_name(); \
        return `"T`"; \
    endfunction

`define uvm_object_utils_begin(T) `uvm_object_utils(T)
`define uvm_object_utils_end
`define uvm_field_int(VAR, FLAGS)
`define uvm_field_enum(TYPE, VAR, FLAGS)

`define uvm_component_utils(T) \
    typedef uvm_component_registry #(T, `"T`") type_id; \
    static function type_id get_type(); \
        return type_id::get(); \
    endfunction \
    virtual function string get_type_name(); \
        return `"T`"; \
    endfunction

// Analysis implementation ports: the generic base only carries the imp handle,
// the user class supplies write_<SFX>() itself.
`define uvm_analysis_imp_decl(SFX) \
    class uvm_analysis_imp``SFX #(type T = uvm_object, type IMP = uvm_component) \
            extends uvm_port_base #(T); \
        IMP m_imp; \
        function new(string name, IMP imp); \
            super.new(name, imp); \
            m_imp = imp; \
        endfunction \
    endclass

// Parameterized classes (uvm_component_param_utils / uvm_object_param_utils) need their own
// macros: the plain variants reject a type with #(...) in it and pyslang then reports the
// first UVM macro of every parameterized class as undefined.
`define uvm_object_param_utils(T) `uvm_object_utils(T)
`define uvm_component_param_utils(T) `uvm_component_utils(T)

`endif // UVM_MIN_STUB_MACROS
