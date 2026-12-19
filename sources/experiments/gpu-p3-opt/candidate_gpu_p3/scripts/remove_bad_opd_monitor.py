from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()
start = s.find('\t// operand-collector bank/slot trace')
assert start != -1
end = s.find('\t// ALU last_tid / tmask trace', start)
assert end != -1
s = s[:start] + s[end:]
p.write_text(s)
print('removed failed hierarchical opd monitor')
