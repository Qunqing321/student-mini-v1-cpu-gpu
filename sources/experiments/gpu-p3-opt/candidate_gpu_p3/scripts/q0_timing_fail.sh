#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
Q=$R/work/runs/q0-timing
echo "== recovery log"
tail -30 "$Q/recovery-from-base.log" 2>/dev/null
echo "== q0 timing reports"
R2=$R/work/orfs/reports/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-timing-q0
ls -lt "$R2" | head -8
for f in "$R2"/*fresh*; do [ -f "$f" ] && echo "$f $(stat -c %s "$f")"; done
echo "== drt log"
tail -25 "$R2/drt_antennas.fresh.log" 2>/dev/null
echo "== fresh odb"
ls -lh $R/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-timing-q0/5_2_route.fresh.odb 2>/dev/null
