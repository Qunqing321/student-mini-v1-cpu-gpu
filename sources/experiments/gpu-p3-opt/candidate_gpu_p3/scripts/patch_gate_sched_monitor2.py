from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()
old = '$display("SCHED cta_fire=%b cta_wid=%b active=%b sched_valid=%b sched_ready=%b sched_wid=%b sched_cta=%b", cta_fire, cta_wid, active_warps, schedule_valid, schedule_ready, schedule_wid, schedule_cta_id);'
new = '$display("SCHED cta_fire=%b cta_wid=%b active=%b stalled=%b ibuf=%b ready=%b sched_warps=%b sched_valid=%b sched_ready=%b sched_wid=%b sched_cta=%b", cta_fire, cta_wid, active_warps, stalled_warps, ibuf_full, ready_warps, schedule_warps, schedule_valid, schedule_ready, schedule_wid, schedule_cta_id);'
assert s.count(old) == 1, s.count(old)
p.write_text(s.replace(old, new, 1))
print('patched')
