from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()
marker = '// expanded module instance: cta_dispatcher'
pos = s.index(marker)
needle = 'wire busy;\n'
idx = s.index(needle, pos) + len(needle)
mon = '''                                        integer dbg_cta = 0;
                                        always @(posedge clk) begin
                                            if (busy && dbg_cta < 20) begin
                                                $display("CTA_DISP busy=%b fire=%b PC=%h param=%h init=%b", busy, cta_fire, cta_PC, cta_param, cta_init);
                                                dbg_cta <= dbg_cta + 1;
                                            end
                                        end
'''
if 'CTA_DISP' not in s:
    s = s[:idx] + mon + s[idx:]
    p.write_text(s)
    print('patched', p)
else:
    print('already patched')
