`timescale 1ns/1ps
module tb;
reg clk=0, reset=1, cmd_valid=0; reg [9:0] function_id=0; reg [31:0] in0=0,in1=0; wire cmd_ready, rsp_valid; reg rsp_ready=1; wire [31:0] out;
always #5 clk=~clk;
cfu_q511_rq8 dut(.clk(clk),.reset(reset),.cmd_valid(cmd_valid),.cmd_ready(cmd_ready),.function_id(function_id),.inputs_0(in0),.inputs_1(in1),.rsp_valid(rsp_valid),.rsp_ready(rsp_ready),.rsp_outputs_0(out));
integer errors=0;
initial begin
  #20; reset=0; #10;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h00000000; in1=32'h3f800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=0 in0=0 scale=3f800000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h00000000; in1=32'h3f000000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=0 in0=0 scale=3f000000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h00000000; in1=32'h3c800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=0 in0=0 scale=3c800000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h00000000; in1=32'h41800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=0 in0=0 scale=41800000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h00000000; in1=32'h37800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=0 in0=0 scale=37800000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h00000000; in1=32'h47800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=0 in0=0 scale=47800000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h00000001; in1=32'h3f800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000800) begin errors=errors+1; $display("FAIL fid=0 in0=1 scale=3f800000 got=%08x exp=00000800", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h00000001; in1=32'h3f000000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000400) begin errors=errors+1; $display("FAIL fid=0 in0=1 scale=3f000000 got=%08x exp=00000400", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h00000001; in1=32'h3c800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000020) begin errors=errors+1; $display("FAIL fid=0 in0=1 scale=3c800000 got=%08x exp=00000020", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h00000001; in1=32'h41800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00007fff) begin errors=errors+1; $display("FAIL fid=0 in0=1 scale=41800000 got=%08x exp=00007fff", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h00000001; in1=32'h37800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=0 in0=1 scale=37800000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h00000001; in1=32'h47800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00007fff) begin errors=errors+1; $display("FAIL fid=0 in0=1 scale=47800000 got=%08x exp=00007fff", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'hffffffff; in1=32'h3f800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hfffff800) begin errors=errors+1; $display("FAIL fid=0 in0=-1 scale=3f800000 got=%08x exp=fffff800", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'hffffffff; in1=32'h3f000000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hfffffc00) begin errors=errors+1; $display("FAIL fid=0 in0=-1 scale=3f000000 got=%08x exp=fffffc00", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'hffffffff; in1=32'h3c800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hffffffe0) begin errors=errors+1; $display("FAIL fid=0 in0=-1 scale=3c800000 got=%08x exp=ffffffe0", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'hffffffff; in1=32'h41800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hffff8000) begin errors=errors+1; $display("FAIL fid=0 in0=-1 scale=41800000 got=%08x exp=ffff8000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'hffffffff; in1=32'h37800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=0 in0=-1 scale=37800000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'hffffffff; in1=32'h47800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hffff8000) begin errors=errors+1; $display("FAIL fid=0 in0=-1 scale=47800000 got=%08x exp=ffff8000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h00003039; in1=32'h3f800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00007fff) begin errors=errors+1; $display("FAIL fid=0 in0=12345 scale=3f800000 got=%08x exp=00007fff", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h00003039; in1=32'h3f000000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00007fff) begin errors=errors+1; $display("FAIL fid=0 in0=12345 scale=3f000000 got=%08x exp=00007fff", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h00003039; in1=32'h3c800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00007fff) begin errors=errors+1; $display("FAIL fid=0 in0=12345 scale=3c800000 got=%08x exp=00007fff", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h00003039; in1=32'h41800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00007fff) begin errors=errors+1; $display("FAIL fid=0 in0=12345 scale=41800000 got=%08x exp=00007fff", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h00003039; in1=32'h37800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000182) begin errors=errors+1; $display("FAIL fid=0 in0=12345 scale=37800000 got=%08x exp=00000182", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h00003039; in1=32'h47800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00007fff) begin errors=errors+1; $display("FAIL fid=0 in0=12345 scale=47800000 got=%08x exp=00007fff", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'hffffcfc7; in1=32'h3f800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hffff8000) begin errors=errors+1; $display("FAIL fid=0 in0=-12345 scale=3f800000 got=%08x exp=ffff8000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'hffffcfc7; in1=32'h3f000000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hffff8000) begin errors=errors+1; $display("FAIL fid=0 in0=-12345 scale=3f000000 got=%08x exp=ffff8000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'hffffcfc7; in1=32'h3c800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hffff8000) begin errors=errors+1; $display("FAIL fid=0 in0=-12345 scale=3c800000 got=%08x exp=ffff8000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'hffffcfc7; in1=32'h41800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hffff8000) begin errors=errors+1; $display("FAIL fid=0 in0=-12345 scale=41800000 got=%08x exp=ffff8000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'hffffcfc7; in1=32'h37800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hfffffe7e) begin errors=errors+1; $display("FAIL fid=0 in0=-12345 scale=37800000 got=%08x exp=fffffe7e", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'hffffcfc7; in1=32'h47800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hffff8000) begin errors=errors+1; $display("FAIL fid=0 in0=-12345 scale=47800000 got=%08x exp=ffff8000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h00007fff; in1=32'h3f800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00007fff) begin errors=errors+1; $display("FAIL fid=0 in0=32767 scale=3f800000 got=%08x exp=00007fff", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h00007fff; in1=32'h3f000000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00007fff) begin errors=errors+1; $display("FAIL fid=0 in0=32767 scale=3f000000 got=%08x exp=00007fff", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h00007fff; in1=32'h3c800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00007fff) begin errors=errors+1; $display("FAIL fid=0 in0=32767 scale=3c800000 got=%08x exp=00007fff", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h00007fff; in1=32'h41800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00007fff) begin errors=errors+1; $display("FAIL fid=0 in0=32767 scale=41800000 got=%08x exp=00007fff", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h00007fff; in1=32'h37800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000400) begin errors=errors+1; $display("FAIL fid=0 in0=32767 scale=37800000 got=%08x exp=00000400", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h00007fff; in1=32'h47800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00007fff) begin errors=errors+1; $display("FAIL fid=0 in0=32767 scale=47800000 got=%08x exp=00007fff", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'hffff8000; in1=32'h3f800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hffff8000) begin errors=errors+1; $display("FAIL fid=0 in0=-32768 scale=3f800000 got=%08x exp=ffff8000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'hffff8000; in1=32'h3f000000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hffff8000) begin errors=errors+1; $display("FAIL fid=0 in0=-32768 scale=3f000000 got=%08x exp=ffff8000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'hffff8000; in1=32'h3c800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hffff8000) begin errors=errors+1; $display("FAIL fid=0 in0=-32768 scale=3c800000 got=%08x exp=ffff8000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'hffff8000; in1=32'h41800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hffff8000) begin errors=errors+1; $display("FAIL fid=0 in0=-32768 scale=41800000 got=%08x exp=ffff8000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'hffff8000; in1=32'h37800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hfffffc00) begin errors=errors+1; $display("FAIL fid=0 in0=-32768 scale=37800000 got=%08x exp=fffffc00", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'hffff8000; in1=32'h47800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hffff8000) begin errors=errors+1; $display("FAIL fid=0 in0=-32768 scale=47800000 got=%08x exp=ffff8000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h000186a0; in1=32'h3f800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00007fff) begin errors=errors+1; $display("FAIL fid=0 in0=100000 scale=3f800000 got=%08x exp=00007fff", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h000186a0; in1=32'h3f000000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00007fff) begin errors=errors+1; $display("FAIL fid=0 in0=100000 scale=3f000000 got=%08x exp=00007fff", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h000186a0; in1=32'h3c800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00007fff) begin errors=errors+1; $display("FAIL fid=0 in0=100000 scale=3c800000 got=%08x exp=00007fff", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h000186a0; in1=32'h41800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00007fff) begin errors=errors+1; $display("FAIL fid=0 in0=100000 scale=41800000 got=%08x exp=00007fff", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h000186a0; in1=32'h37800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000c35) begin errors=errors+1; $display("FAIL fid=0 in0=100000 scale=37800000 got=%08x exp=00000c35", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'h000186a0; in1=32'h47800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00007fff) begin errors=errors+1; $display("FAIL fid=0 in0=100000 scale=47800000 got=%08x exp=00007fff", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'hfffe7960; in1=32'h3f800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hffff8000) begin errors=errors+1; $display("FAIL fid=0 in0=-100000 scale=3f800000 got=%08x exp=ffff8000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'hfffe7960; in1=32'h3f000000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hffff8000) begin errors=errors+1; $display("FAIL fid=0 in0=-100000 scale=3f000000 got=%08x exp=ffff8000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'hfffe7960; in1=32'h3c800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hffff8000) begin errors=errors+1; $display("FAIL fid=0 in0=-100000 scale=3c800000 got=%08x exp=ffff8000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'hfffe7960; in1=32'h41800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hffff8000) begin errors=errors+1; $display("FAIL fid=0 in0=-100000 scale=41800000 got=%08x exp=ffff8000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'hfffe7960; in1=32'h37800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hfffff3cb) begin errors=errors+1; $display("FAIL fid=0 in0=-100000 scale=37800000 got=%08x exp=fffff3cb", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=0; in0=32'hfffe7960; in1=32'h47800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hffff8000) begin errors=errors+1; $display("FAIL fid=0 in0=-100000 scale=47800000 got=%08x exp=ffff8000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'h00000000; in1=32'h3c800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=1 in0=0 scale=3c800000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'h00000000; in1=32'h3f800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=1 in0=0 scale=3f800000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'h00000000; in1=32'h3f000000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=1 in0=0 scale=3f000000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'h00000001; in1=32'h3c800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=1 in0=1 scale=3c800000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'h00000001; in1=32'h3f800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=1 in0=1 scale=3f800000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'h00000001; in1=32'h3f000000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=1 in0=1 scale=3f000000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'hffffffff; in1=32'h3c800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=1 in0=-1 scale=3c800000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'hffffffff; in1=32'h3f800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=1 in0=-1 scale=3f800000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'hffffffff; in1=32'h3f000000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=1 in0=-1 scale=3f000000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'h00003039; in1=32'h3c800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=1 in0=12345 scale=3c800000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'h00003039; in1=32'h3f800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=1 in0=12345 scale=3f800000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'h00003039; in1=32'h3f000000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=1 in0=12345 scale=3f000000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'hffffcfc7; in1=32'h3c800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=1 in0=-12345 scale=3c800000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'hffffcfc7; in1=32'h3f800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=1 in0=-12345 scale=3f800000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'hffffcfc7; in1=32'h3f000000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=1 in0=-12345 scale=3f000000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'h00400000; in1=32'h3c800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000040) begin errors=errors+1; $display("FAIL fid=1 in0=4194304 scale=3c800000 got=%08x exp=00000040", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'h00400000; in1=32'h3f800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000001) begin errors=errors+1; $display("FAIL fid=1 in0=4194304 scale=3f800000 got=%08x exp=00000001", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'h00400000; in1=32'h3f000000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000002) begin errors=errors+1; $display("FAIL fid=1 in0=4194304 scale=3f000000 got=%08x exp=00000002", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'hffc00000; in1=32'h3c800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hffffffc0) begin errors=errors+1; $display("FAIL fid=1 in0=-4194304 scale=3c800000 got=%08x exp=ffffffc0", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'hffc00000; in1=32'h3f800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hffffffff) begin errors=errors+1; $display("FAIL fid=1 in0=-4194304 scale=3f800000 got=%08x exp=ffffffff", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'hffc00000; in1=32'h3f000000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hfffffffe) begin errors=errors+1; $display("FAIL fid=1 in0=-4194304 scale=3f000000 got=%08x exp=fffffffe", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'h000f4240; in1=32'h3c800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h0000000f) begin errors=errors+1; $display("FAIL fid=1 in0=1000000 scale=3c800000 got=%08x exp=0000000f", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'h000f4240; in1=32'h3f800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=1 in0=1000000 scale=3f800000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'h000f4240; in1=32'h3f000000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=1 in0=1000000 scale=3f000000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'hfff0bdc0; in1=32'h3c800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hfffffff1) begin errors=errors+1; $display("FAIL fid=1 in0=-1000000 scale=3c800000 got=%08x exp=fffffff1", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'hfff0bdc0; in1=32'h3f800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=1 in0=-1000000 scale=3f800000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'hfff0bdc0; in1=32'h3f000000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h00000000) begin errors=errors+1; $display("FAIL fid=1 in0=-1000000 scale=3f000000 got=%08x exp=00000000", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'h40000000; in1=32'h3c800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h0000007f) begin errors=errors+1; $display("FAIL fid=1 in0=1073741824 scale=3c800000 got=%08x exp=0000007f", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'h40000000; in1=32'h3f800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h0000007f) begin errors=errors+1; $display("FAIL fid=1 in0=1073741824 scale=3f800000 got=%08x exp=0000007f", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'h40000000; in1=32'h3f000000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'h0000007f) begin errors=errors+1; $display("FAIL fid=1 in0=1073741824 scale=3f000000 got=%08x exp=0000007f", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'hc0000000; in1=32'h3c800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hffffff80) begin errors=errors+1; $display("FAIL fid=1 in0=-1073741824 scale=3c800000 got=%08x exp=ffffff80", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'hc0000000; in1=32'h3f800000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hffffff80) begin errors=errors+1; $display("FAIL fid=1 in0=-1073741824 scale=3f800000 got=%08x exp=ffffff80", out); end
  @(posedge clk); #1;
  @(negedge clk); cmd_valid=1; function_id=1; in0=32'hc0000000; in1=32'h3f000000;
  @(posedge clk); #1; cmd_valid=0;
  @(posedge clk); #1; if (out !== 32'hffffff80) begin errors=errors+1; $display("FAIL fid=1 in0=-1073741824 scale=3f000000 got=%08x exp=ffffff80", out); end
  @(posedge clk); #1;
  $display("DONE errors=%0d", errors); $finish;
end
endmodule
