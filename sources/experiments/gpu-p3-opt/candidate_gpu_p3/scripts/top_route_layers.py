import re
from pathlib import Path
for name in ['5_1_grt.log', '5_2_route.tmp.log']:
    p = Path('/mnt/d/student-mini-v1-gpu-resign/work/orfs/logs/sky130hd/vortex_physical_top/student-mini-gpu-final-1d0e952a1866a64e') / name
    if not p.exists():
        print(name, 'missing')
        continue
    text = p.read_text(errors='replace')
    print('==', name)
    for m in re.finditer(r'.*(set_routing_layers|MAX_ROUTING_LAYER|met5).*', text):
        line = m.group(0).strip()
        if len(line) < 300:
            print(line[:280])
