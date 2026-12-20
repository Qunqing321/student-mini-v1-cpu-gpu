#!/usr/bin/env bash
set -uo pipefail
W=/mnt/d/student-mini-v1-gpu-resign/work/runs/096c020c2ea822812e561464c6430d4596066e1729cdec8d792f5dd6426fc8a0
for f in "$W"/antenna1*.log; do
  echo "=== $(basename "$f")"
  grep -E 'STUDENT_MINI_ANTENNA_(BEFORE|AFTER|MODE)' "$f" | tail -4
  grep -E 'Number of violations' "$f" | tail -1
  grep -E 'DRT-1231|Error' "$f" | tail -1
done
