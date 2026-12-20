#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign/inputs/sources
echo "== pycache names matching accelerator/native"
ls "$R/scripts/__pycache__" | grep -i -E 'accelerator|native|deepseek' | sort
echo "== all pycache count"
ls "$R/scripts/__pycache__" | wc -l
echo "== deepseek refs anywhere"
grep -rln 'deepseek_v32' "$R" --exclude-dir=.git 2>/dev/null | head -20
echo "== p1/p2/p3 placement refs"
grep -rn 'p1-placement\|p2-placement\|p3-placement\|physical-packages/accelerator' "$R/scripts" "$R/tests" 2>/dev/null | head -20
echo "== native accelerator mentions"
grep -rn 'native.accelerator\|native_accelerator' "$R/scripts" "$R/tests" "$R/integration" 2>/dev/null | head -30
