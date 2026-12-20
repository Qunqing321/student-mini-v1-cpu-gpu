#!/usr/bin/env bash
for v in /home/qunqing/venv312 /home/qunqing/venv-openram /home/qunqing/hosttools; do
  echo "== $v"
  ls "$v/bin/python"* 2>/dev/null | head -3
  for p in "$v"/bin/python "$v"/bin/python3; do
    [ -x "$p" ] && "$p" -c "import sys;print(sys.version.split()[0]);import torch;print('torch',torch.__version__)" 2>&1 | head -3
  done
done
echo "== pip cache torch"
find /home/qunqing/.cache -iname 'torch*' 2>/dev/null | head -10
echo "== candidate elapsed"
python3 - <<'PY'
import json
p='/mnt/d/student-mini-v1-cpu-gpu/sources/build/student-mini/native-nano/876398eac822028468e275044f350988a847429d5c3a2f3aed2be1e74ca47572/candidate.json'
d=json.load(open(p))
print(d.get('elapsed_seconds'))
print(d.get('artifacts'))
PY
