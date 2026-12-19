`timescale 1ns/1ps
module cpu_boundary_replay(input wire sys_clk,output wire [7:0] uart_data,output wire uart_valid);
  wire actual_serial_sink_ready;
  wire actual_serial_source_valid;
  wire actual_sim_trace;
  wire [7:0] actual_serial_source_data;
  cpu_memory_environment independent_memory(.sys_clk(sys_clk));
  sim actual(
    .asic_reset_i(independent_memory.build_soc_coursesimsoc_int_rst),
    .serial_sink_data(8'h00),
    .serial_sink_valid(1'b0),
    .serial_sink_ready(actual_serial_sink_ready),
    .serial_source_data(actual_serial_source_data),
    .serial_source_ready(1'b1),
    .serial_source_valid(actual_serial_source_valid),
    .sim_trace(actual_sim_trace),
    .sys_clk(sys_clk)
  );
  assign uart_data=actual_serial_source_data;
  assign uart_valid=actual_serial_source_valid;
endmodule
module cpu_memory_environment(input wire sys_clk, output reg build_soc_coursesimsoc_int_rst);
  initial build_soc_coursesimsoc_int_rst = 1'd1;
  always @(posedge sys_clk) build_soc_coursesimsoc_int_rst <= 1'd0;
endmodule
