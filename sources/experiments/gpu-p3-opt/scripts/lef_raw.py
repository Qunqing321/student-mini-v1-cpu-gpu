from pathlib import Path
import re
p = Path('/mnt/d/student-mini-v1-gpu-resign/work/macros/outward/vortex_dp_80x64_w4.lef')
t = p.read_text(errors='replace')
for pin in ['vssd1', 'vccd1']:
    i = t.find('PIN ' + pin)
    print('=====', pin, 'at', i)
    print(t[i:i+2500])
print('===== OBS section')
i = t.find('OBS')
print(t[i:i+1500])
