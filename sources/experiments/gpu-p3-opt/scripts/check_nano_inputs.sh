#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign/inputs/sources
C=/mnt/d/student-mini-v1-cpu-gpu/sources/build/student-mini/native-nano/876398eac822028468e275044f350988a847429d5c3a2f3aed2be1e74ca47572
echo "== candidate artifact shas"
sha256sum "$C"/fp32.pt "$C"/ptq.npz "$C"/candidate.json "$C"/inputs.json
echo "== sources model shas"
sha256sum "$R"/shared/python/soc_ai_labs/student_mini_nano_model.py "$R"/shared/python/soc_ai_labs/student_mini_nano_runtime.py "$R"/scripts/train_student_mini_native_nano.py "$R"/scripts/train_student_mini_nano.py "$R"/scripts/audit_student_mini_native_quality.py 2>&1
echo "== spec.json anywhere"
find /mnt/d/student-mini-v1-gpu-resign /mnt/d/student-mini-v1-cpu-gpu -name 'spec.json' 2>/dev/null | head -20
echo "== deepseek refs in litex_contract"
grep -n 'deepseek' "$R"/shared/python/soc_ai_labs/litex_contract.py
echo "== torch"
cd "$R" && python3 -c "import torch,sys;print(torch.__version__, sys.version)" 2>&1 | head -5
