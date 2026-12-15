from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()

anchor = '''\t// Trace: /mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-boundary/79a313736ae169f5f5def856c037d6ac7476a0dec4a9e2eec5be1ddc612bd875/mini_Vortex/src/Vortex.sv:111:5
\twire [0:0] per_cluster_busy;
'''
assert s.count(anchor) == 1
mon = '''\t// data bypass diagnostics
\tinteger dbg_dcw = 0;
\talways @(posedge clk) begin
\t\tif (!reset && (dbg_dcw < 240)) begin
\t\t\tif (dcw_req_valid && dcw_req_ready) begin
\t\t\t\t$display("DCWREQ mask=%b rw=%b a0=%h a1=%h bt=%h d=%h tag=%h",
\t\t\t\t\tdcw_req_mask, dcw_req_rw, dcw_req_addr[28:0], dcw_req_addr[57:29],
\t\t\t\t\tdcw_req_byteen, dcw_req_data, dcw_req_tag);
\t\t\t\tdbg_dcw <= dbg_dcw + 1;
\t\t\tend
\t\t\tif ((dcw_state == 2'd1) && mem_req_valid[1] && mem_req_ready[1]) begin
\t\t\t\t$display("DCWLINE rw=%b addr=%h bt=%h d=%h",
\t\t\t\t\tmem_req_rw[1], mem_req_addr[1*26+:26], mem_req_byteen[1*64+:64],
\t\t\t\t\tmem_req_data[1*512+:512]);
\t\t\t\tdbg_dcw <= dbg_dcw + 1;
\t\t\tend
\t\t\tif (dcw_rsp_valid && dcw_rsp_ready) begin
\t\t\t\t$display("DCWRSP mask=%b d=%h tag=%h", dcw_rsp_mask, dcw_rsp_data, dcw_rsp_tag);
\t\t\t\tdbg_dcw <= dbg_dcw + 1;
\t\t\tend
\t\tend
\tend
''' + anchor
s = s.replace(anchor, mon, 1)
p.write_text(s)

p2 = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/processor.cpp')
s2 = p2.read_text()
old = '''          {
            static int dbg_rd = 0;
            if (dbg_rd < 20) {
              std::cout << "MEM_RD b=" << b << " byte=0x" << std::hex << byte_addr << std::dec
                        << " data=";
              for (int k = 0; k < 8; ++k) std::cout << std::hex << (int)mem_req->data[k] << " ";
              std::cout << std::dec << std::endl;
              ++dbg_rd;
            }
          }
'''
assert s2.count(old) == 1, s2.count(old)
new = '''          {
            static int dbg_rd = 0;
            static int dbg_stack = 0;
            if (dbg_rd < 20) {
              std::cout << "MEM_RD b=" << b << " byte=0x" << std::hex << byte_addr << std::dec
                        << " data=";
              for (int k = 0; k < 8; ++k) std::cout << std::hex << (int)mem_req->data[k] << " ";
              std::cout << std::dec << std::endl;
              ++dbg_rd;
            }
            if (byte_addr >= 0xFFFE0000ull && dbg_stack < 120) {
              std::cout << "MEM_RD_STACK b=" << b << " byte=0x" << std::hex << byte_addr << std::dec
                        << " data=";
              for (int k = 0; k < 16; ++k) std::cout << std::hex << (int)mem_req->data[k] << " ";
              std::cout << std::dec << std::endl;
              ++dbg_stack;
            }
          }
'''
s2 = s2.replace(old, new, 1)
p2.write_text(s2)
print('word-adapter + stack-read monitors installed')
