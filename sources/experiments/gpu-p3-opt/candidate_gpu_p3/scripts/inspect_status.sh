#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign/inputs/sources
echo "== Status references"
grep -rn '\bStatus\b' "$R"/shared/python/soc_ai_labs "$R"/tests "$R"/scripts 2>/dev/null | grep -v __pycache__ | head -40
echo "== deepseek in p1 test"
grep -n 'deepseek\|Status' "$R"/tests/rtl/test_student_mini_p1.py
echo "== litex_contract head"
head -80 "$R"/shared/python/soc_ai_labs/litex_contract.py
echo "== spec hash"
sha256sum /mnt/d/student-mini-v1-cpu-gpu/sources/grading/student-mini/spec.json
echo "== torch envs"
ls -d /home/qunqing/*venv* /home/qunqing/*conda* /opt/*conda* 2>/dev/null
for p in python3.10 python3.11 python3.12 python3.13 python3.14; do command -v $p >/dev/null && $p -c "import torch;print('$p',torch.__version__)" 2>/dev/null; done
