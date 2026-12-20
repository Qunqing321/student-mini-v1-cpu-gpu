#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
L=$R/work/runs/q2-recovery/fix-nodiodes2.log
echo "== tail"
tail -25 "$L"
echo "== drc"
D=$R/work/orfs/reports/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_route_drc.nodiodes2.rpt
if [ -f "$D" ]; then
  echo "count $(grep -c 'violation type' "$D")"
  head -12 "$D"
else
  echo missing
fi
echo "== odb"
ls -lh "$R/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.nodiodes2.odb" 2>/dev/null
echo "== antenna log"
tail -5 "$R/work/orfs/reports/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/drt_antennas.nodiodes2.log" 2>/dev/null
