#!/usr/bin/env bash
for f in /mnt/d/student-mini-v1-gpu-resign/inputs/baseline-blocks/q0/abstract/vortex_physical_top_q0.lef /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-shift-q0/vortex_physical_top_q0.lef; do
  echo "=== $f"
  grep -n -A10 '^  PIN busy_o' "$f" | head -14
done
