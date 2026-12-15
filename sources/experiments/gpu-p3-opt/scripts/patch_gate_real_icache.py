from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()
# revert ICache passthrough (keep real cache; keep the addr_stc and memory-map fixes)
old = "localparam PASSTHRU = 1'd1; // gate replay: use documented cache bypass (see gate-replay-derivation.json)"
assert s.count(old) == 1, s.count(old)
s = s.replace(old, "localparam PASSTHRU = 1'd0;", 1)
old2 = "localparam BYPASS_ENABLE = 1'd1; // gate replay: force ICache bypass wrapper path"
assert s.count(old2) == 1, s.count(old2)
s = s.replace(old2, "localparam BYPASS_ENABLE = 1'd0;", 1)
p.write_text(s)
print('real icache restored with fixed bank address')
