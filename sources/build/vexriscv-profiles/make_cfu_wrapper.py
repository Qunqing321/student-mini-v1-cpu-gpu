#!/usr/bin/env python3
"""Build the CFU wrapper (VexRiscv core + Q511/RQ8 custom function unit).

The generated VexRiscv_FullCfu.v from pythondata-cpu-vexriscv exposes the
CfuPlugin command/response ports.  LiteX's use_external_variant expects a
module named VexRiscv with only the standard CPU ports, so this script renames
the generated core to VexRiscvCore and wraps it with a small CFU unit.

Function IDs (CfuPlugin encoding = {instr[31:25], instr[14:12]}):
  0x000 = Q511(value, scale) -> int16 in the low 16 bits (sign-extended)
  0x001 = RQ8(value, scale)  -> int8 in the low 8 bits (sign-extended)
Any other function returns 0x80000000 (software fallback sentinel).
"""
from __future__ import annotations

import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORE = HERE / "VexRiscv_Full_4k_cfu_core.v"
OUT = HERE / "VexRiscv_Full_4k_cfu.v"

CFU = r'''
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
'''


def main() -> int:
    source = CORE.read_text(encoding="utf-8")
    if "module VexRiscv (" not in source:
        raise SystemExit("core module not found")
    source = source.replace("module VexRiscv (", "module VexRiscvCore (", 1)
    start = source.index("module VexRiscvCore (")
    end = source.index(");", start) + 2
    header_end = source.index("\n", start) + 1
    ports = source[header_end:end]
    if ports.rstrip().endswith(");"):
        ports = ports.rstrip()[:-2]
    lines = ports.splitlines()
    standard, cfu = [], []
    for line in lines:
        if "CfuPlugin_bus_" in line:
            cfu.append(line)
        else:
            standard.append(line)
    standard_ports = "\n".join(standard)
    wire_names = []
    for line in standard:
        m = re.search(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*[,\s]*$", line.strip())
        if m and not line.strip().startswith("module") and ("input" in line or "output" in line):
            wire_names.append(m.group(1))
    connections = [f"    .{name}({name})" for name in wire_names]
    connections += [
        "    .CfuPlugin_bus_cmd_valid(cfu_cmd_valid)",
        "    .CfuPlugin_bus_cmd_ready(cfu_cmd_ready)",
        "    .CfuPlugin_bus_cmd_payload_function_id(cfu_function_id)",
        "    .CfuPlugin_bus_cmd_payload_inputs_0(cfu_inputs_0)",
        "    .CfuPlugin_bus_cmd_payload_inputs_1(cfu_inputs_1)",
        "    .CfuPlugin_bus_rsp_valid(cfu_rsp_valid)",
        "    .CfuPlugin_bus_rsp_ready(cfu_rsp_ready)",
        "    .CfuPlugin_bus_rsp_payload_outputs_0(cfu_outputs_0)",
    ]
    conn = ",\n".join(connections)
    wrapper = f'''
module VexRiscv (
{standard_ports}
);
  wire        cfu_cmd_valid;
  wire        cfu_cmd_ready;
  wire [9:0]  cfu_function_id;
  wire [31:0] cfu_inputs_0;
  wire [31:0] cfu_inputs_1;
  wire        cfu_rsp_valid;
  wire        cfu_rsp_ready;
  wire [31:0] cfu_outputs_0;

  VexRiscvCore core (
{conn}
  );

  cfu_q511_rq8 cfu (
    .clk(clk),
    .reset(reset),
    .cmd_valid(cfu_cmd_valid),
    .cmd_ready(cfu_cmd_ready),
    .function_id(cfu_function_id),
    .inputs_0(cfu_inputs_0),
    .inputs_1(cfu_inputs_1),
    .rsp_valid(cfu_rsp_valid),
    .rsp_ready(cfu_rsp_ready),
    .rsp_outputs_0(cfu_outputs_0)
  );
endmodule
'''
    OUT.write_text(source + wrapper + CFU, encoding="utf-8")
    print(OUT, OUT.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
