#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign/work/runs/q2-recovery
for f in anta1.log anta1-split.log anta1-near.log; do
  echo "== $f"
  grep -a 'STUDENT_MINI_ANTENNA_AFTER' "$R/$f" | tail -2
  grep -a 'Number of violations' "$R/$f" | tail -3
  tail -4 "$R/$f"
done
echo "== fresh route drc"
grep -a 'Number of violations' /mnt/d/student-mini-v1-gpu-resign/work/orfs/reports/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_route_drc.fresh.rpt 2>/dev/null | tail -3
