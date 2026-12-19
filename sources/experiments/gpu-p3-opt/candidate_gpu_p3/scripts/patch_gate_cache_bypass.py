from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()
old = "localparam PASSTHRU = 1'd0;"
assert s.count(old) == 2, s.count(old)
s = s.replace(old, "localparam PASSTHRU = 1'd1; // gate replay: use documented cache bypass (see gate-replay-derivation.json)", 2)
p.write_text(s)
print('icache/dcache bypass enabled')
