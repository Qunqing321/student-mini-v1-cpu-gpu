from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/work/top-config/top.v.buffered')
lines = p.read_text(errors='replace').splitlines()
print('lines', len(lines))
n = 0
for ln in lines:
    if 'buf_2' in ln:
        n += 1
        if n <= 5:
            print(ln[:240])
print('buf_2 lines', n)
n2 = sum(1 for ln in lines if 'top_port_buf' in ln)
print('top_port_buf lines', n2)
