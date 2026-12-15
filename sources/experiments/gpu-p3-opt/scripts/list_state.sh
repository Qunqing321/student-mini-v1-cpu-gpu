#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
for d in q0-shift q1-shift q2-recovery q3-shift q0-pull q0-timing; do
  echo "== $d"
  ls "$R/work/runs/$d"
done
echo "=== results"
for q in q0 q1 q2 q3; do
  echo "== $q"
  ls $R/work/orfs/results/sky130hd/vortex_physical_top_$q/*/6_final.odb $R/work/orfs/results/sky130hd/vortex_physical_top_$q/*/6_final.spef 2>/dev/null
done
