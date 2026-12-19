import json
from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/work/orfs/logs/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-timing-q0/5_1_grt.json')
d = json.loads(p.read_text())
for k, v in d.items():
    if 'slack' in k.lower() or 'tns' in k.lower() or 'timing' in k.lower():
        print(k, v)
print('keys', list(d.keys())[:40])
