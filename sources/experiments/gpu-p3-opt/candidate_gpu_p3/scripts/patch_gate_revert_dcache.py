from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()
needle = "localparam PASSTHRU = 1'd1; // gate replay: use documented cache bypass (see gate-replay-derivation.json)"
print('count', s.count(needle))
# keep the first (ICache), revert the second (DCache)
i1 = s.find(needle)
i2 = s.find(needle, i1 + 1)
assert i1 != -1 and i2 != -1
s = s[:i2] + "localparam PASSTHRU = 1'd0;" + s[i2+len(needle):]
p.write_text(s)
print('dcache passthru reverted')
