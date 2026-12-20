#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign/work/orfs/reports/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2
ls -lt "$R" | head -12
for f in "$R"/5_route_drc.anta1*.rpt; do
  echo "== $f"
  head -25 "$f"
done
