from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/work/macros/outward/vortex_dp_80x64_w4.outwardonly.lef')
lines = p.read_text().splitlines()
for i, line in enumerate(lines):
    if line.strip() == 'PIN din0[0]':
        print('\n'.join(lines[i:i+18]))
        break
print('pins', sum(1 for l in lines if l.strip().startswith('PIN ')))
