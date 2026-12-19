#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
F=$R/work/macros/outward/vortex_dp_80x64_w4.lef
/usr/bin/python3 - <<PY
import re
text=open("$F").read()
for m in re.finditer(r'PIN (\S+)\n(.*?)\n  END', text, re.S):
    name=m.group(1); body=m.group(2)
    layers=sorted(set(re.findall(r'LAYER (\w+)', body)))
    print(name, layers)
PY
