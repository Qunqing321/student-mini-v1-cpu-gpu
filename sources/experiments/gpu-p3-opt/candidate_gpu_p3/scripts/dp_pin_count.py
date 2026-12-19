import json
import re
from pathlib import Path
R = Path('/mnt/d/student-mini-v1-gpu-resign')
p = json.loads((R / 'work/macros/outward/dp.json').read_text())
print('dogbone pins', len(p['pins']))
lef = (R / 'work/macros/out/vortex_dp_80x64_w4/vortex_dp_80x64_w4.lef').read_text()
pins = re.findall(r'^\s*PIN\s+(\S+)', lef, re.M)
print('lef pins', len(pins))
print('no dogbone', sorted(set(pins) - set(p['pins'])))
