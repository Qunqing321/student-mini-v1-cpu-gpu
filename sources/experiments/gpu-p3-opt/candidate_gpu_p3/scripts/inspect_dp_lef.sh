#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
echo "== LEF pins"
grep -n 'PIN \|LAYER met\|RECT ' "$R/work/macros/outward/vortex_dp_80x64_w4.lef" | head -50
echo "== dp.json"
/usr/bin/python3 - <<PY
import json
p="$R/work/macros/outward/dp.json"
d=json.load(open(p))
print(json.dumps(d, indent=1)[:2500])
PY
