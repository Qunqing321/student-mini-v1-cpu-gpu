from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/work/gate-netlist/build_cmd.txt')
s = p.read_text()
bad = '/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/vortex-build/sw/runtime/librtlsim.so.obj_dir'
print('count before', s.count(bad))
s = s.replace(bad + ' ', '', 1)
p.write_text(s)
print('count after', Path('/mnt/d/student-mini-v1-gpu-resign/work/gate-netlist/build_cmd.txt').read_text().count(bad))
