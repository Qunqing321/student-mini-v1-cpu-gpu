from pathlib import Path

files = [
    Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/rtlsim_shim.sv'),
    Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/tests/rtl/student_mini_gpu_physical_bridge_netlist.sv'),
]
for p in files:
    lines = p.read_text().splitlines(keepends=True)
    lines = [l for l in lines if l.strip() != '/*verilator hier_block*/']
    m = next(i for i, l in enumerate(lines) if l.startswith('module '))
    e = next(i for i in range(m, len(lines)) if lines[i].rstrip().endswith(');'))
    lines.insert(e + 1, '  /*verilator hier_block*/\n')
    p.write_text(''.join(lines))
    print('patched', p, 'after line', e + 1)
