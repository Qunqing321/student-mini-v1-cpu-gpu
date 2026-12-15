from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()
anchor = '\t\t\t\t\t\t\t\tassign fetch.clk = clk;'
assert s.count(anchor) == 1
mon = '''									integer dbg_fb = 0;
									always @(posedge clk) begin
										if (!reset && (dbg_fb < 120) &&
										    (f_req_valid || f_pending || f_valid || mini_physical_Vortex.fetch_rsp_valid)) begin
											$display("FDBG st=%d req=%b pend=%b bank=%b pc=%h addr=%h instr=%h rspv=%b rspd=%h rtag=%h",
												f_state, f_req_valid, f_pending, f_bank, f_pc,
												mini_physical_Vortex.fetch_req_addr, f_instr,
												mini_physical_Vortex.fetch_rsp_valid,
												mini_physical_Vortex.fetch_rsp_data[31:0],
												mini_physical_Vortex.mem_rsp_tag[0*10+:10]);
											dbg_fb <= dbg_fb + 1;
										end
									end
''' + anchor
s = s.replace(anchor, mon, 1)
p.write_text(s)

p2 = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/processor.cpp')
s2 = p2.read_text()
old = '''          if (dbg_mem < 60) {
            std::cout << "MEM_REQ b=" << b'''
assert s2.count(old) == 1, s2.count(old)
new = '''          if (dbg_mem < 240 && (device_->mem_req_addr[b] != 0)) {
            std::cout << "MEM_REQ b=" << b'''
s2 = s2.replace(old, new, 1)
p2.write_text(s2)
print('fetch monitor + nonzero mem monitor installed')
