#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign/work/runs/q2-recovery
ls -lt "$R" | head -12
echo "== antenna logs"
for f in anta1.log anta2.log anta3.log anta4.log; do
  if [ -f "$R/$f" ]; then
    echo "== $f"
    grep -a 'STUDENT_MINI_ANTENNA_AFTER' "$R/$f" | tail -2
    grep -a 'Number of violations' "$R/$f" | tail -2
  fi
done
echo "== recovery tail"
tail -15 "$R/recovery.log"
echo "== q2 drc files"
ls -lt /mnt/d/student-mini-v1-gpu-resign/work/orfs/reports/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_route_drc* 2>/dev/null | head -6
