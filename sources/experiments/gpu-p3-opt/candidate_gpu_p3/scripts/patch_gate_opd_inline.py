from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
lines = p.read_text().splitlines(keepends=True)

target = 'opd_buffer_n_st2[gpr_rd_opd_st2[b * 2+:2] * 128+:128] = gpr_rd_data_st2[32 * (b * 4)+:128];'
idx = next(i for i, l in enumerate(lines) if target in l)
prev = idx - 1
while prev >= 0 and 'if (gpr_rd_valid_st2[b])' not in lines[prev]:
    prev -= 1
assert prev >= 0, 'if not found'
if not lines[prev].rstrip().endswith('begin'):
    lines[prev] = lines[prev].rstrip('\n') + ' begin\n'
indent = lines[prev][:len(lines[prev]) - len(lines[prev].lstrip())]
assign_indent = lines[idx][:len(lines[idx]) - len(lines[idx].lstrip())]
lines.insert(idx + 1, assign_indent + 'if (b == 1 && (gpr_rd_reg_st1[b * 4+:4] == 4\'d0))\n')
lines.insert(idx + 2, assign_indent + '\t$display("OPD b=%0d opd=%0d reg=%0d d=%h", b, gpr_rd_opd_st2[b * 2+:2], gpr_rd_reg_st1[b * 4+:4], gpr_rd_data_st2[32 * (b * 4)+:128]);\n')
lines.insert(idx + 3, indent + 'end\n')
p.write_text(''.join(lines))
print('in-place opd trace installed with begin/end')
