#!/usr/bin/env bash
L=$(ls -dt /mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/native-nano/*/ | head -1)
echo "work=$L"
tail -4 /mnt/d/student-mini-v1-gpu-resign/work/nano-train.log
echo "== files"
ls -l "$L" | head -20
echo "== hashes"
sha256sum "$L/fp32.pt" "$L/ptq.npz" "$L/qat.pt" "$L/qat.npz" 2>&1
echo "== quality"
/home/qunqing/venv312/bin/python - <<PY
import json
p="$L/candidate.json"
d=json.load(open(p))
print('elapsed', d.get('elapsed_seconds'))
for k,v in d['quality'].items():
    print(k, sum(r['passed'] for r in v), '/', len(v), ''.join('1' if r['passed'] else '0' for r in v))
print('lineage', {k:(v['sha256'],v['quantized_sha256']) for k,v in d['lineage'].items()})
PY
