from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()
needle = 'wire schedule_fire = schedule_valid && schedule_ready;\n'
assert s.count(needle) == 1, s.count(needle)
mon = '''wire schedule_fire = schedule_valid && schedule_ready;
                                        integer dbg_sched = 0;
                                        always @(posedge clk) begin
                                            if (dbg_sched < 40 && (cta_fire || schedule_valid || (active_warps != 0))) begin
                                                $display("SCHED cta_fire=%b cta_wid=%b active=%b sched_valid=%b sched_ready=%b sched_wid=%b sched_cta=%b", cta_fire, cta_wid, active_warps, schedule_valid, schedule_ready, schedule_wid, schedule_cta_id);
                                                dbg_sched <= dbg_sched + 1;
                                            end
                                        end
'''
if 'SCHED cta_fire' not in s:
    s = s.replace(needle, mon, 1)
    p.write_text(s)
    print('patched')
else:
    print('already')
