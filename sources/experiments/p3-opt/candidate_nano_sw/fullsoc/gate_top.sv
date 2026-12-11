`timescale 1ns/1ps
module cpu_boundary_replay(input wire sys_clk, output wire [7:0] uart_data,
                           output wire uart_valid, output wire dbg_rst,
                           output wire [8:0] dbg_rom_addr, output wire dbg_sim_trace,
                           output wire dbg_clk, output wire dbg_rst_n,
                           output wire [31:0] dbg_rom_data, output wire dbg_clk_regs);
  wire actual_build_soc_coursesimsoc_dfi_p0_act_n;
  wire actual_build_soc_coursesimsoc_dfi_p0_cas_n;
  wire actual_build_soc_coursesimsoc_dfi_p0_cke;
  wire actual_build_soc_coursesimsoc_dfi_p0_cs_n;
  wire actual_build_soc_coursesimsoc_dfi_p0_odt;
  wire actual_build_soc_coursesimsoc_dfi_p0_ras_n;
  wire actual_build_soc_coursesimsoc_dfi_p0_rddata_en;
  wire actual_build_soc_coursesimsoc_dfi_p0_reset_n;
  wire actual_build_soc_coursesimsoc_dfi_p0_we_n;
  wire actual_build_soc_coursesimsoc_dfi_p0_wrdata_en;
  wire actual_serial_sink_ready;
  wire actual_serial_source_valid;
  wire actual_sim_trace;
  wire [12:0] actual_build_soc_coursesimsoc_dfi_p0_address;
  wire [1:0] actual_build_soc_coursesimsoc_dfi_p0_bank;
  wire [127:0] actual_build_soc_coursesimsoc_dfi_p0_wrdata;
  wire [15:0] actual_build_soc_coursesimsoc_dfi_p0_wrdata_mask;
  wire [7:0] actual_serial_source_data;
  cpu_reference_sim reference(.sys_clk(sys_clk), .serial_sink_data(8'h00),
    .serial_sink_valid(1'b0), .serial_source_ready(1'b1));
  cpu_student_mini_physical_top_asic actual(
    .asic_reset_i(reference.build_soc_coursesimsoc_int_rst),
    .build_soc_coursesimsoc_dfi_p0_act_n(actual_build_soc_coursesimsoc_dfi_p0_act_n),
    .build_soc_coursesimsoc_dfi_p0_cas_n(actual_build_soc_coursesimsoc_dfi_p0_cas_n),
    .build_soc_coursesimsoc_dfi_p0_cke(actual_build_soc_coursesimsoc_dfi_p0_cke),
    .build_soc_coursesimsoc_dfi_p0_cs_n(actual_build_soc_coursesimsoc_dfi_p0_cs_n),
    .build_soc_coursesimsoc_dfi_p0_odt(actual_build_soc_coursesimsoc_dfi_p0_odt),
    .build_soc_coursesimsoc_dfi_p0_ras_n(actual_build_soc_coursesimsoc_dfi_p0_ras_n),
    .build_soc_coursesimsoc_dfi_p0_rddata_en(actual_build_soc_coursesimsoc_dfi_p0_rddata_en),
    .build_soc_coursesimsoc_dfi_p0_rddata_valid(reference.build_soc_coursesimsoc_dfi_p0_rddata_valid),
    .build_soc_coursesimsoc_dfi_p0_reset_n(actual_build_soc_coursesimsoc_dfi_p0_reset_n),
    .build_soc_coursesimsoc_dfi_p0_we_n(actual_build_soc_coursesimsoc_dfi_p0_we_n),
    .build_soc_coursesimsoc_dfi_p0_wrdata_en(actual_build_soc_coursesimsoc_dfi_p0_wrdata_en),
    .serial_sink_ready(actual_serial_sink_ready),
    .serial_sink_valid(1'b0),
    .serial_source_ready(1'b1),
    .serial_source_valid(actual_serial_source_valid),
    .sim_trace(actual_sim_trace),
    .sys_clk(sys_clk),
    .build_soc_coursesimsoc_dfi_p0_address(actual_build_soc_coursesimsoc_dfi_p0_address),
    .build_soc_coursesimsoc_dfi_p0_bank(actual_build_soc_coursesimsoc_dfi_p0_bank),
    .build_soc_coursesimsoc_dfi_p0_rddata(reference.build_soc_coursesimsoc_dfi_p0_rddata),
    .build_soc_coursesimsoc_dfi_p0_wrdata(actual_build_soc_coursesimsoc_dfi_p0_wrdata),
    .build_soc_coursesimsoc_dfi_p0_wrdata_mask(actual_build_soc_coursesimsoc_dfi_p0_wrdata_mask),
    .serial_sink_data(8'h00),
    .serial_source_data(actual_serial_source_data)
  );
  assign uart_data = actual_serial_source_data;
  assign uart_valid = actual_serial_source_valid;
  assign dbg_rst = actual.asic_reset_i;
  assign dbg_rom_addr = actual.bank_00.address;
  assign dbg_sim_trace = actual.sim_trace;
  assign dbg_clk = actual.clknet_leaf_0_sys_clk;
  assign dbg_rst_n = actual.net28243;
  assign dbg_rom_data = actual.bank_00.data;
  assign dbg_clk_regs = actual.clknet_leaf_1587_sys_clk_regs;
endmodule
