#!/usr/bin/env bash
set -euo pipefail
R=/mnt/d/student-mini-v1-gpu-resign
i=0
for q in q0_LL q1_LR q2_UL q3_UR; do
  cp "$R/inputs/block-configs/q$i/macro-placement.tcl" "$R/work/blocks/$q/macro-placement.tcl"
  i=$((i+1))
done
ls -l "$R/work/blocks/q0_LL/macro-placement.tcl" "$R/work/blocks/q3_UR/macro-placement.tcl"
