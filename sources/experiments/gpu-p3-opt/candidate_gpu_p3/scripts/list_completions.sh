#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
for f in "$R"/work/runs/*/completion.json; do
  echo "== $f"
  python3 - "$f" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
print(d.get('status'), d.get('design'), d.get('variant'))
print('result:', d.get('result_directory'))
print('reason:', d.get('reason'))
PY
done
