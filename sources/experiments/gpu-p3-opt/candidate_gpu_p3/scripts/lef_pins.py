import re
from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/work/macros/outward/vortex_dp_80x64_w4.lef')
text = p.read_text(errors='replace')
# split pins
starts = [m.start() for m in re.finditer(r'^\s*PIN\s+(\S+)', text, re.M)]
starts.append(len(text))
from collections import Counter
layer_count = Counter()
met12_pins = []
for i in range(len(starts)-1):
    chunk = text[starts[i]:starts[i+1]]
    name = re.match(r'\s*PIN\s+(\S+)', chunk).group(1)
    layers = re.findall(r'LAYER\s+(\S+)\s*;', chunk)
    layer_count.update(layers)
    if 'met1' in layers or 'met2' in layers:
        rects = re.findall(r'LAYER\s+(met[12])\s*;(.*?)(?=LAYER|PORT|END)', chunk, re.S)
        info = []
        for lyr, body in rects:
            rs = re.findall(r'RECT\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)', body)
            info.append((lyr, rs[:3]))
        met12_pins.append((name, layers, info))
print('layer total', layer_count)
print('met1/met2 pins', len(met12_pins))
for x in met12_pins[:20]:
    print(x)
