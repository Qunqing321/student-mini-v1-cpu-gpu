from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()
old = 'assign cta_init = ~warp_skip_init_r;\n'
assert s.count(old) == 1, s.count(old)
new = 'assign cta_init = 1\'b0; // gate replay: kernel has no .init section; RTL warp_skip_init=1\n'
p.write_text(s.replace(old, new, 1))
print('patched')
