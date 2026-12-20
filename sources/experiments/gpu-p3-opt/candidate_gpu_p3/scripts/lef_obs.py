import re
from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/work/macros/outward/vortex_dp_80x64_w4.lef')
text = p.read_text(errors='replace')
print('size', p.stat().st_size)
m = re.search(r'MACRO\s+(\S+)', text)
print('macro', m.group(1) if m else None)
sz = re.search(r'SIZE\s+([\d.]+)\s+BY\s+([\d.]+)', text)
print('size', sz.groups() if sz else None)
# count OBS geometries per layer
obs = re.search(r'OBS(.*?)END\s*', text, re.S)
print('has OBS', bool(obs))
if obs:
    body = obs.group(1)
    for layer, body2 in re.findall(r'LAYER\s+(\S+)\s*;(.*?)(?=LAYER\s+\S+\s*;|$)', body, re.S):
        rects = re.findall(r'RECT\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)', body2)
        print(layer, 'rects', len(rects), 'first', rects[:2])
# pin layers
pins = re.findall(r'PIN\s+(\S+).*?LAYER\s+(\S+)\s*;(.*?)END\s+\1', text, re.S)
from collections import Counter
print('pins', len(pins), Counter(l for _, l, _ in pins))
