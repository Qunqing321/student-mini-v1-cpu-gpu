from pathlib import Path

files = [
    Path('/mnt/d/student-mini-v1-gpu-resign/work/blocks/q0_LL/block.v'),
    Path('/mnt/d/student-mini-v1-gpu-resign/work/blocks/q1_LR/block.v'),
    Path('/mnt/d/student-mini-v1-gpu-resign/work/blocks/q2_UL/block.v'),
    Path('/mnt/d/student-mini-v1-gpu-resign/work/blocks/q3_UR/block.v'),
]
for p in files:
    lines = p.read_text().splitlines(keepends=True)
    lines = [l for l in lines if l.strip() != '/*verilator hier_block*/']
    m = next(i for i, l in enumerate(lines) if l.startswith('module '))
    e = next(i for i in range(m, len(lines)) if lines[i].rstrip().endswith(');'))
    lines.insert(e + 1, '  /*verilator hier_block*/\n')
    p.write_text(''.join(lines))
    print('patched', p, 'after line', e + 1)
