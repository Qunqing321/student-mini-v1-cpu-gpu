import json
from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/work/orfs/logs/sky130hd/vortex_physical_top/student-mini-gpu-final-525254a10d59c8cc/5_1_grt.json')
d = json.loads(p.read_text())
for k, v in d.items():
    if 'wirelength' in k or 'layer' in k.lower() or 'max_routing' in k.lower():
        print(k, v)
