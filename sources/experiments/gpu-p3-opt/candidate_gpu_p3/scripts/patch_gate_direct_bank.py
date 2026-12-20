from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()
end_marker = '// Trace: /mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-boundary/79a313736ae169f5f5def856c037d6ac7476a0dec4a9e2eec5be1ddc612bd875/mini_Vortex/src/VX_cache.sv:266:5'
repl = '''// gate replay: single-bank/single-request direct connection (bypass the
// generated stream-xbar whose wide struct slice corrupts the bank line addr).
assign per_bank_core_req_valid[0] = core_req_valid[0];
assign per_bank_core_req_addr[0*26+:26] = core_req_line_addr[0*26+:26];
assign per_bank_core_req_rw[0] = core_req_rw[0];
assign per_bank_core_req_wsel[0*4+:4] = core_req_wsel[0*4+:4];
assign per_bank_core_req_byteen[0*4+:4] = core_req_byteen[0*4+:4];
assign per_bank_core_req_data[0*32+:32] = core_req_data[0*32+:32];
assign per_bank_core_req_tag[0*3+:3] = core_req_tag[0*3+:3];
assign per_bank_core_req_attr[0*13+:13] = core_req_attr[0*13+:13];
assign per_bank_core_req_idx[0+:1] = 1'b0;
assign core_req_ready[0] = per_bank_core_req_ready[0];
'''
count = 0
pos = 0
out = []
while True:
    x = s.find('core_req_xbar(', pos)
    if x == -1:
        out.append(s[pos:])
        break
    inst = s.rfind('mini_physical_VX_stream_xbar #(', 0, x)
    assert inst != -1
    b = s.find(end_marker, x)
    assert b != -1
    out.append(s[pos:inst])
    out.append(repl)
    pos = b
    count += 1
assert count == 2, count
p.write_text(''.join(out))
print('direct bank connection installed', count)
