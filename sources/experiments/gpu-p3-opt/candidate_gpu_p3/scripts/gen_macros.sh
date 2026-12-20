#!/usr/bin/env bash
set -euo pipefail
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
export PDK_ROOT=/home/qunqing/.ciel/ciel/sky130/versions/120b0bd69c745825a0b8b76f364043a1cd08bb6a
export OPENRAM_TECH=/home/qunqing/OpenRAM/technology
export PYTHONPATH=/home/qunqing/openram-src-pkg
cd /home/qunqing/OpenRAM
for n in vortex_sp_64x128_w8 vortex_dp_80x64_w4 vortex_sp_32x1024_w4; do
  echo "=== $n $(date)"
  /home/qunqing/venv-openram/bin/python sram_compiler.py -v "$WORK/macros/configs/$n.py" > "$LOGS/openram_$n.log" 2>&1
  echo "$n exit=$?"
done
