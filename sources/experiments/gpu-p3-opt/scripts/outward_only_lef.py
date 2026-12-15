#!/usr/bin/env python3
"""Rewrite the dp macro LEF so dogbone pins expose only the outward landings.

The original OpenRAM pin shapes are inside/at the macro boundary; the router can
connect to them and short against the internal met1/met2/met3 shapes.  For every
pin that has an outward dogbone, replace its PORT geometry with the dogbone
shapes (met3/met4 landings outside the boundary).  Pins without a dogbone
(addr0, clk0, csb0, power) keep their original geometry.
"""
import json
import re
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
src = R / 'work/macros/out/vortex_dp_80x64_w4/vortex_dp_80x64_w4.lef'
dog = R / 'work/macros/outward/dp.json'
out = R / 'work/macros/outward/vortex_dp_80x64_w4.outwardonly.lef'

extras = json.loads(dog.read_text())['pins']
text = src.read_text()
lines = text.splitlines()

result = []
i = 0
while i < len(lines):
    line = lines[i]
    m = re.match(r'^(\s*)PIN\s+(\S+)\s*$', line)
    if not m:
        result.append(line)
        i += 1
        continue
    indent, name = m.group(1), m.group(2)
    result.append(line)
    i += 1
    # copy lines until the pin's PORT block
    while i < len(lines) and not re.match(r'^\s*PORT\s*$', lines[i]):
        result.append(lines[i])
        i += 1
    if i >= len(lines) or name not in extras:
        continue
    # skip the original PORT block (through its END)
    assert re.match(r'^\s*PORT\s*$', lines[i])
    i += 1
    while i < len(lines) and not re.match(r'^\s*END\s*$', lines[i]):
        i += 1
    assert i < len(lines)
    i += 1  # skip PORT END
    # write outward-only PORT
    result.append('  PORT')
    for layer in ('met3', 'met4'):
        rects = [(l, r) for l, r in extras[name] if l == layer]
        if not rects:
            continue
        result.append(f'    LAYER {layer} ;')
        for _, r in rects:
            result.append(f'      RECT  {r[0]:.3f} {r[1]:.3f} {r[2]:.3f} {r[3]:.3f} ;')
    result.append('  END')

out.write_text('\n'.join(result) + '\n')
print(out)
print('pins replaced', len(extras))
