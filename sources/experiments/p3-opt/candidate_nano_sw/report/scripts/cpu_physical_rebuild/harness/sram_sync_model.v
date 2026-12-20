// Zero-delay cycle model of the OpenRAM 32x1024 4-byte-mask single-write/single-read macro.
// Inputs are captured on posedge; writes/read output update on negedge, like the real macro.
`timescale 1ns/1ps
module vortex_sp_32x1024_w4(
`ifdef USE_POWER_PINS
    vccd1, vssd1,
`endif
    clk0, csb0, wmask0, addr0, din0,
    clk1, csb1, addr1, dout1
);
  parameter NUM_WMASKS = 4;
  parameter DATA_WIDTH = 32;
  parameter ADDR_WIDTH = 10;
  localparam RAM_DEPTH = 1 << ADDR_WIDTH;
`ifdef USE_POWER_PINS
  inout vccd1, vssd1;
`endif
  input clk0, csb0;
  input [NUM_WMASKS-1:0] wmask0;
  input [ADDR_WIDTH-1:0] addr0;
  input [DATA_WIDTH-1:0] din0;
  input clk1, csb1;
  input [ADDR_WIDTH-1:0] addr1;
  output reg [DATA_WIDTH-1:0] dout1;

  reg [DATA_WIDTH-1:0] mem [0:RAM_DEPTH-1];
  reg csb0_r, csb1_r;
  reg [NUM_WMASKS-1:0] wmask0_r;
  reg [ADDR_WIDTH-1:0] addr0_r, addr1_r;
  reg [DATA_WIDTH-1:0] din0_r;
  integer lane;

  always @(posedge clk0) begin
    csb0_r <= csb0;
    wmask0_r <= wmask0;
    addr0_r <= addr0;
    din0_r <= din0;
  end
  always @(negedge clk0) begin
    if (!csb0_r) begin
      for (lane = 0; lane < NUM_WMASKS; lane = lane + 1)
        if (wmask0_r[lane]) mem[addr0_r][lane*8 +: 8] <= din0_r[lane*8 +: 8];
    end
  end
  always @(posedge clk1) begin
    csb1_r <= csb1;
    addr1_r <= addr1;
  end
  always @(negedge clk1) begin
    if (!csb1_r) dout1 <= mem[addr1_r];
  end
endmodule
