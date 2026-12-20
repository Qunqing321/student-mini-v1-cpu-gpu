from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()

anchor = '''\t\t\t\t\t\t\t\t\tinteger dbg_fb = 0;
'''
assert s.count(anchor) == 1
mon = '''\t\t\t\t\t\t\t\t\t// gate replay data-path diagnostics: LSU request, LMEM bank
\t\t\t\t\t\t\t\t\t// request/response.  Event-capped so long runs stay readable.
\t\t\t\t\t\t\t\t\tinteger dbg_data = 0;
\t\t\t\t\t\t\t\t\talways @(posedge clk) begin
\t\t\t\t\t\t\t\t\t\tif (!reset && (dbg_data < 400)) begin
\t\t\t\t\t\t\t\t\t\t\tif (lsu_mem_if[0].req_valid && lsu_mem_if[0].req_ready) begin
\t\t\t\t\t\t\t\t\t\t\t\t$display("LSUREQ mask=%h rw=%b a0=%h bt0=%h ua0=%h tag=%h",
\t\t\t\t\t\t\t\t\t\t\t\t\tlsu_mem_if[0].req_data[324-:4], lsu_mem_if[0].req_data[320],
\t\t\t\t\t\t\t\t\t\t\t\t\tlsu_mem_if[0].req_data[200+:30], lsu_mem_if[0].req_data[56+:4],
\t\t\t\t\t\t\t\t\t\t\t\t\tlsu_mem_if[0].req_data[4+:13], lsu_mem_if[0].req_data[3-:4]);
\t\t\t\t\t\t\t\t\t\t\t\tdbg_data <= dbg_data + 1;
\t\t\t\t\t\t\t\t\t\t\tend
\t\t\t\t\t\t\t\t\t\t\tif (mem_unit.lmem_adapt_if[0].req_valid && mem_unit.lmem_adapt_if[0].req_ready) begin
\t\t\t\t\t\t\t\t\t\t\t\t$display("LMREQ a=%h rw=%b bt=%h d=%h tag=%h",
\t\t\t\t\t\t\t\t\t\t\t\t\tmem_unit.lmem_adapt_if[0].req_data[82-:30], mem_unit.lmem_adapt_if[0].req_data[83],
\t\t\t\t\t\t\t\t\t\t\t\t\tmem_unit.lmem_adapt_if[0].req_data[20-:4], mem_unit.lmem_adapt_if[0].req_data[52-:32],
\t\t\t\t\t\t\t\t\t\t\t\t\tmem_unit.lmem_adapt_if[0].req_data[3-:4]);
\t\t\t\t\t\t\t\t\t\t\t\tdbg_data <= dbg_data + 1;
\t\t\t\t\t\t\t\t\t\t\tend
\t\t\t\t\t\t\t\t\t\t\tif (mem_unit.lmem_adapt_if[0].rsp_valid && mem_unit.lmem_adapt_if[0].rsp_ready) begin
\t\t\t\t\t\t\t\t\t\t\t\t$display("LMRSP d=%h tag=%h",
\t\t\t\t\t\t\t\t\t\t\t\t\tmem_unit.lmem_adapt_if[0].rsp_data[35-:32], mem_unit.lmem_adapt_if[0].rsp_data[3-:4]);
\t\t\t\t\t\t\t\t\t\t\t\tdbg_data <= dbg_data + 1;
\t\t\t\t\t\t\t\t\t\t\tend
\t\t\t\t\t\t\t\t\t\t\tif ((f_state == 2'd0) && schedule_if.valid && !f_valid) begin
\t\t\t\t\t\t\t\t\t\t\t\t$display("SCHED pc=%h lv=%b la=%h",
\t\t\t\t\t\t\t\t\t\t\t\t\tschedule_if.data[29-:30], f_line_valid, f_line_addr);
\t\t\t\t\t\t\t\t\t\t\t\tdbg_data <= dbg_data + 1;
\t\t\t\t\t\t\t\t\t\t\tend
\t\t\t\t\t\t\t\t\t\tend
\t\t\t\t\t\t\t\t\tend
''' + anchor
s = s.replace(anchor, mon, 1)
p.write_text(s)
print('LSU/LMEM data-path monitor installed')
