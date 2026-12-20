#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
RES=$R/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-timing-q0
REP=$R/work/orfs/reports/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-timing-q0
echo "DRC report:"
ls -l "$REP/5_route_drc.anta8.rpt" 2>/dev/null
grep -a -c 'violation type' "$REP/5_route_drc.anta8.rpt" 2>/dev/null || true
cp "$RES/5_2_route.anta8.odb" "$RES/5_2_route.odb"
touch "$RES/5_2_route.odb"
ls -lh "$RES/5_2_route.odb"
