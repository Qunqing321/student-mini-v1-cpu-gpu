from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/work/gate-netlist/1_2_yosys.fixed.v')
lines = p.read_text().splitlines(keepends=True)
# remove any existing pragma at top level
lines = [l for l in lines if l.strip() != '/*verilator hier_block*/']
m = next(i for i, l in enumerate(lines) if l.startswith('module vortex_physical_top '))
e = next(i for i in range(m, len(lines)) if lines[i].rstrip().endswith(');'))
lines.insert(e + 1, '  /*verilator hier_block*/\n')
p.write_text(''.join(lines))
print('patched top after line', e + 1)
