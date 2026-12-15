#!/usr/bin/env bash
# Usage:
#   run_top.sh prepare <q0 completion> <q1 completion> <q2 completion> <q3 completion>
#   run_top.sh run
set -euo pipefail
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
cd "$R"
if [ "${1:-}" = "prepare" ]; then
  shift
  /usr/bin/python3 scripts/prepare_student_mini_gpu_top.py --blocks inputs/partition \
    --block-runs "$1" "$2" "$3" "$4" --out work/top-config
  exit 0
fi
/usr/bin/python3 scripts/run_student_mini_platform_physical.py --platform gpu \
  --config work/top-config/config.mk --parent inputs/partition/completion.json \
  --expected-macros 4 --antenna-rounds 12 --timeout 21600 \
  --post-route-eco --eco-passes 3 > logs/run_top.log 2>&1
