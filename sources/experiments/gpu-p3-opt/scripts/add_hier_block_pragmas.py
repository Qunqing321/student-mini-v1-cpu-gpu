from pathlib import Path

files = [
    Path('/mnt/d/student-mini-v1-gpu-resign/work/blocks/q0_LL/block.v'),
    Path('/mnt/d/student-mini-v1-gpu-resign/work/blocks/q1_LR/block.v'),
    Path('/mnt/d/student-mini-v1-gpu-resign/work/blocks/q2_UL/block.v'),
    Path('/mnt/d/student-mini-v1-gpu-resign/work/blocks/q3_UR/block.v'),
]
for p in files:
    s = p.read_text()
    if '/*verilator hier_block*/' in s:
        print('already', p)
        continue
    lines = s.splitlines(keepends=True)
    idx = next(i for i, l in enumerate(lines) if l.startswith('module '))
    lines.insert(idx, '/*verilator hier_block*/\n')
    p.write_text(''.join(lines))
    print('patched', p)
