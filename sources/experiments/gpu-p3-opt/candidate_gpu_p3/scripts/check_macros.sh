#!/usr/bin/env bash
set -euo pipefail
R=/mnt/d/student-mini-v1-gpu-resign
for n in vortex_sp_64x128_w8 vortex_dp_80x64_w4 vortex_sp_32x1024_w4; do
  lef="$R/work/macros/out/$n/$n.lef"
  if [ -f "$lef" ]; then
    echo "$n: $(grep -m1 SIZE "$lef")"
  else
    echo "$n: not ready"
  fi
done
