from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()
needle = 'wire flush_req_enable = |flush_req_mask;\n'
assert s.count(needle) == 1, s.count(needle)
mon = '''wire flush_req_enable = |flush_req_mask;
                                                integer dbg_ci = 0;
                                                always @(posedge clk) begin
                                                    if (dbg_ci < 40 && (state != 0 || flush_req_enable)) begin
                                                        $display("CACHE_INIT state=%d flush_req=%b flush_done=%b", state, flush_req_enable, flush_done);
                                                        dbg_ci <= dbg_ci + 1;
                                                    end
                                                end
'''
if 'CACHE_INIT state' not in s:
    s = s.replace(needle, mon, 1)
    p.write_text(s)
    print('patched')
else:
    print('already')
