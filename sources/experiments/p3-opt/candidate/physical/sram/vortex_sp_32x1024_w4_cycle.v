// Cycle-accurate simulation model for the delivered OpenRAM macro interface.
//
// The routed top and every power view use the real OpenRAM
// vortex_sp_32x1024_w4 LEF/LIB.  The OpenRAM behavioural view contains
// `$display` debug prints and #delays that make Verilator 5.050 stall at the
// first macro read in this netlist.  This model keeps the same ports,
// parameters and edge-level behaviour as the fixed gatesim macro model:
// posedge clk0/clk1 registers the inputs; negedge clk0 writes and negedge
// clk1 reads.  No debug output or delay primitives are used.
`timescale 1ns / 1ps
module vortex_sp_32x1024_w4(
`ifdef USE_POWER_PINS
    vccd1,
    vssd1,
`endif
    clk0, csb0, wmask0, addr0, din0,
    clk1, csb1, addr1, dout1
);
  parameter NUM_WMASKS = 4;
  parameter DATA_WIDTH = 32;
  parameter ADDR_WIDTH = 10;
  localparam RAM_DEPTH = 1 << ADDR_WIDTH;

`ifdef USE_POWER_PINS
  inout vccd1;
  inout vssd1;
`endif
  input clk0;
  input csb0;
  input [NUM_WMASKS-1:0] wmask0;
  input [ADDR_WIDTH-1:0] addr0;
  input [DATA_WIDTH-1:0] din0;
  input clk1;
  input csb1;
  input [ADDR_WIDTH-1:0] addr1;
  output reg [DATA_WIDTH-1:0] dout1;

  reg [DATA_WIDTH-1:0] mem [0:RAM_DEPTH-1];
  reg csb0_r;
  reg [NUM_WMASKS-1:0] wmask0_r;
  reg [ADDR_WIDTH-1:0] addr0_r;
  reg [DATA_WIDTH-1:0] din0_r;
  reg csb1_r;
  reg [ADDR_WIDTH-1:0] addr1_r;
  integer lane;

  always @(posedge clk0) begin
    csb0_r <= csb0;
    wmask0_r <= wmask0;
    addr0_r <= addr0;
    din0_r <= din0;
  end

  always @(negedge clk0) begin
    if (!csb0_r) begin
      #1;
      for (lane = 0; lane < NUM_WMASKS; lane = lane + 1)
        if (wmask0_r[lane])
          mem[addr0_r][lane*8 +: 8] <= din0_r[lane*8 +: 8];
    end
  end

  always @(posedge clk1) begin
    csb1_r <= csb1;
    addr1_r <= addr1;
  end

  always @(negedge clk1) begin
    if (!csb1_r)
      #1 dout1 <= mem[addr1_r];
  end
endmodule
