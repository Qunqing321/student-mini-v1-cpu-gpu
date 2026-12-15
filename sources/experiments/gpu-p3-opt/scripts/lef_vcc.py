from pathlib import Path
t = Path('/mnt/d/student-mini-v1-gpu-resign/work/macros/outward/vortex_dp_80x64_w4.lef').read_text(errors='replace')
i = t.find('PIN vccd1')
print(t[i:i+1800])
