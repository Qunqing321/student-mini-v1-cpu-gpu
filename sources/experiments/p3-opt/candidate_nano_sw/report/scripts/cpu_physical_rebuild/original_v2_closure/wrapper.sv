`timescale 1ns/1ps
module cpu_boundary_replay(
  input  wire        sys_clk,
  input  wire        asic_reset_i,
  input  wire        dfi_rddata_valid,
  input  wire [63:0] dfi_rddata_lo,
  input  wire [63:0] dfi_rddata_hi,
  output wire [12:0] dfi_address,
  output wire [1:0]  dfi_bank,
  output wire        dfi_cas_n,
  output wire        dfi_cke,
  output wire        dfi_cs_n,
  output wire        dfi_odt,
  output wire        dfi_ras_n,
  output wire        dfi_rddata_en,
  output wire        dfi_reset_n,
  output wire        dfi_we_n,
  output wire        dfi_wrdata_en,
  output wire [63:0] dfi_wrdata_lo,
  output wire [63:0] dfi_wrdata_hi,
  output wire [15:0] dfi_wrdata_mask,
  output wire [7:0]  uart_data,
  output wire        uart_valid
);
  wire [127:0] dfi_rddata = {dfi_rddata_hi, dfi_rddata_lo};
  wire [127:0] actual_build_soc_coursesimsoc_dfi_p0_wrdata;
  wire [0:0] actual_build_soc_coursesimsoc_dfi_p0_act_n;
  wire [0:0] actual_build_soc_coursesimsoc_dfi_p0_cas_n;
  wire [0:0] actual_build_soc_coursesimsoc_dfi_p0_cke;
  wire [0:0] actual_build_soc_coursesimsoc_dfi_p0_cs_n;
  wire [0:0] actual_build_soc_coursesimsoc_dfi_p0_odt;
  wire [0:0] actual_build_soc_coursesimsoc_dfi_p0_ras_n;
  wire [0:0] actual_build_soc_coursesimsoc_dfi_p0_rddata_en;
  wire [0:0] actual_build_soc_coursesimsoc_dfi_p0_reset_n;
  wire [0:0] actual_build_soc_coursesimsoc_dfi_p0_we_n;
  wire [0:0] actual_build_soc_coursesimsoc_dfi_p0_wrdata_en;
  wire [0:0] actual_serial_sink_ready;
  wire [0:0] actual_serial_source_valid;
  wire [0:0] actual_sim_trace;
  wire [12:0] actual_build_soc_coursesimsoc_dfi_p0_address;
  wire [1:0] actual_build_soc_coursesimsoc_dfi_p0_bank;
  wire [15:0] actual_build_soc_coursesimsoc_dfi_p0_wrdata_mask;
  wire [7:0] actual_serial_source_data;
  cpu_student_mini_physical_top_asic actual(
    .asic_reset_i(asic_reset_i),
    .build_soc_coursesimsoc_dfi_p0_act_n(actual_build_soc_coursesimsoc_dfi_p0_act_n),
    .build_soc_coursesimsoc_dfi_p0_cas_n(actual_build_soc_coursesimsoc_dfi_p0_cas_n),
    .build_soc_coursesimsoc_dfi_p0_cke(actual_build_soc_coursesimsoc_dfi_p0_cke),
    .build_soc_coursesimsoc_dfi_p0_cs_n(actual_build_soc_coursesimsoc_dfi_p0_cs_n),
    .build_soc_coursesimsoc_dfi_p0_odt(actual_build_soc_coursesimsoc_dfi_p0_odt),
    .build_soc_coursesimsoc_dfi_p0_ras_n(actual_build_soc_coursesimsoc_dfi_p0_ras_n),
    .build_soc_coursesimsoc_dfi_p0_rddata_en(actual_build_soc_coursesimsoc_dfi_p0_rddata_en),
    .build_soc_coursesimsoc_dfi_p0_rddata_valid(dfi_rddata_valid),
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
    .build_soc_coursesimsoc_dfi_p0_rddata(dfi_rddata),
    .build_soc_coursesimsoc_dfi_p0_wrdata(actual_build_soc_coursesimsoc_dfi_p0_wrdata),
    .build_soc_coursesimsoc_dfi_p0_wrdata_mask(actual_build_soc_coursesimsoc_dfi_p0_wrdata_mask),
    .serial_sink_data(8'h00),
    .serial_source_data(actual_serial_source_data)
  );
  assign dfi_address     = actual_build_soc_coursesimsoc_dfi_p0_address;
  assign dfi_bank        = actual_build_soc_coursesimsoc_dfi_p0_bank;
  assign dfi_cas_n       = actual_build_soc_coursesimsoc_dfi_p0_cas_n;
  assign dfi_cke         = actual_build_soc_coursesimsoc_dfi_p0_cke;
  assign dfi_cs_n        = actual_build_soc_coursesimsoc_dfi_p0_cs_n;
  assign dfi_odt         = actual_build_soc_coursesimsoc_dfi_p0_odt;
  assign dfi_ras_n       = actual_build_soc_coursesimsoc_dfi_p0_ras_n;
  assign dfi_rddata_en   = actual_build_soc_coursesimsoc_dfi_p0_rddata_en;
  assign dfi_reset_n     = actual_build_soc_coursesimsoc_dfi_p0_reset_n;
  assign dfi_we_n        = actual_build_soc_coursesimsoc_dfi_p0_we_n;
  assign dfi_wrdata_en   = actual_build_soc_coursesimsoc_dfi_p0_wrdata_en;
  assign dfi_wrdata_lo   = actual_build_soc_coursesimsoc_dfi_p0_wrdata[63:0];
  assign dfi_wrdata_hi   = actual_build_soc_coursesimsoc_dfi_p0_wrdata[127:64];
  assign dfi_wrdata_mask = actual_build_soc_coursesimsoc_dfi_p0_wrdata_mask;
  assign uart_data       = actual_serial_source_data;
  assign uart_valid      = actual_serial_source_valid;
endmodule
