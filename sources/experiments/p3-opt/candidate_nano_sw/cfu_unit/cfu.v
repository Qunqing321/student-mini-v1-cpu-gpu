module cfu_q511_rq8 (
  input  wire        clk,
  input  wire        reset,
  input  wire        cmd_valid,
  output wire        cmd_ready,
  input  wire [9:0]  function_id,
  input  wire [31:0] inputs_0,
  input  wire [31:0] inputs_1,
  output reg         rsp_valid,
  input  wire        rsp_ready,
  output reg  [31:0] rsp_outputs_0
);
  wire [7:0]  exponent = inputs_1[30:23];
  wire [23:0] significand = {1'b1, inputs_1[22:0]};
  wire        scale_valid = (inputs_1[31] == 1'b0) && (exponent >= 8'd111) && (exponent <= 8'd143);
  wire [31:0] magnitude32 = inputs_0[31] ? (~inputs_0 + 32'd1) : inputs_0;
  wire [63:0] product = {32'd0, magnitude32} * {40'd0, significand};

  function [63:0] round_shift_even;
    input [63:0] value;
    input [5:0]  shift;
    reg   [63:0] quotient, remainder, half;
    begin
      quotient  = value >> shift;
      remainder = value & ((64'd1 << shift) - 64'd1);
      half      = 64'd1 << (shift - 1'b1);
      round_shift_even = quotient + ((remainder > half) ||
                         ((remainder == half) && quotient[0]));
    end
  endfunction

  function [63:0] round_div_even;
    input [63:0] numerator;
    input [63:0] denominator;
    reg   [63:0] quotient, remainder, half;
    begin
      quotient  = numerator / denominator;
      remainder = numerator % denominator;
      half      = denominator >> 1;
      round_div_even = quotient + ((remainder > half) ||
                        ((remainder == half) && (denominator[0] == 1'b0) && quotient[0]));
    end
  endfunction

  wire signed [8:0] q5_shift = $signed({1'b0, exponent}) - 9'sd139;
  wire [63:0] q5_scaled = (q5_shift >= 0)
      ? (product << q5_shift[5:0])
      : round_shift_even(product, -q5_shift[5:0]);
  wire [31:0] q5_result = inputs_0[31]
      ? (q5_scaled >= 64'd32768 ? 32'hFFFF8000 : (32'd0 - q5_scaled[31:0]))
      : (q5_scaled >= 64'd32767 ? 32'h00007FFF : q5_scaled[31:0]);

  wire signed [8:0] rq_shift = 9'sd128 - $signed({1'b0, exponent});
  wire [63:0] rq_magnitude = {32'd0, magnitude32};
  wire [63:0] rq_numerator = (rq_shift >= 0)
      ? (rq_magnitude << rq_shift[5:0])
      : (rq_magnitude >> (-rq_shift[5:0]));
  wire [63:0] rq_scaled = round_div_even(rq_numerator, {40'd0, significand});
  wire [31:0] rq_result = inputs_0[31]
      ? (rq_scaled >= 64'd128 ? 32'hFFFFFF80 : (32'd0 - rq_scaled[7:0]))
      : (rq_scaled >= 64'd127 ? 32'h0000007F : rq_scaled[7:0]);

  assign cmd_ready = ~rsp_valid;

  always @(posedge clk) begin
    if (reset) begin
      rsp_valid     <= 1'b0;
      rsp_outputs_0 <= 32'd0;
    end else if (cmd_valid && cmd_ready) begin
      rsp_valid <= 1'b1;
      if (!scale_valid)
        rsp_outputs_0 <= 32'h80000000;
      else case (function_id)
        10'd0:   rsp_outputs_0 <= q5_result;
        10'd1:   rsp_outputs_0 <= rq_result;
        default: rsp_outputs_0 <= 32'h80000000;
      endcase
    end else if (rsp_valid && rsp_ready) begin
      rsp_valid <= 1'b0;
    end
  end
endmodule
