from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()
old_cta = "assign cta_init = 1'b0; // gate replay: kernel has no .init section; RTL warp_skip_init=1\n"
assert s.count(old_cta) == 1
s = s.replace(old_cta, 'assign cta_init = ~warp_skip_init_r;\n', 1)
count = s.count('localparam STATE_DONE = 4;')
print('state_done occurrences', count)
s = s.replace('localparam STATE_DONE = 4;', 'localparam STATE_DONE = 5; // Yosys re-encoded FSM DONE state')
p.write_text(s)
print('patched')
