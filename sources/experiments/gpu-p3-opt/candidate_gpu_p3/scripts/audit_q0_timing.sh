#!/usr/bin/env bash
set -u
R=/mnt/d/student-mini-v1-gpu-resign
V=student-mini-gpu-block-timing-q0
RES=$R/work/orfs/results/sky130hd/vortex_physical_top_q0/$V
cp "$RES/6_final.ant.v" "$RES/6_final.v"
cp "$RES/5_1_grt.sdc" "$RES/6_final.sdc"
python3 "$R/scripts/audit_block.py" --work "$R/work/runs/q0-timing" \
  --results "$RES" --reports "$R/work/orfs/reports/sky130hd/vortex_physical_top_q0/$V" \
  --design vortex_physical_top_q0 --variant "$V" --expected-macros 8 --antenna 0 \
  --config "$R/work/runs/q0-timing/config.mk" > "$R/work/runs/q0-timing/audit-final2.log" 2>&1
echo rc=$?
grep -a '"status"\|macro_audit\|"drc"\|"antenna' "$R/work/runs/q0-timing/completion.json" | head -10
