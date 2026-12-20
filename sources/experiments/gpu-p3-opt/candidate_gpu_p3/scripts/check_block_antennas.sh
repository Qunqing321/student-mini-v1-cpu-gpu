#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
Q3=$R/work/orfs/results/sky130hd/vortex_physical_top_q3/student-mini-gpu-block-final-36cd905a95977457
for b in q0 q1 q2 q3; do
  case $b in
    q0) D=$R/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-shift-q0;;
    q1) D=$R/work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-3b5e548feab6024f;;
    q2) D=$R/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2;;
    q3) D=$R/work/orfs/results/sky130hd/vortex_physical_top_q3/student-mini-gpu-block-final-36cd905a95977457;;
  esac
  echo "== $b"
  echo "v ANTENNA count: $(grep -c 'ANTENNA_' "$D/6_final.v" 2>/dev/null)"
  echo "spef ANTENNA count: $(grep -c 'ANTENNA_' "$D/6_final.spef" 2>/dev/null)"
  echo "v ANTENNA_215: $(grep -c 'ANTENNA_215' "$D/6_final.v" 2>/dev/null)"
  echo "spef ANTENNA_215: $(grep -c 'ANTENNA_215' "$D/6_final.spef" 2>/dev/null)"
  ls -lh "$D/6_final.v" "$D/6_final.spef" "$D/6_final.odb" 2>/dev/null
done
