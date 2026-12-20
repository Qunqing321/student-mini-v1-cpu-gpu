#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
REP=$R/work/orfs/reports/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-timing-q0
RES=$R/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-timing-q0
echo "DRC count: $(grep -c 'violation type' "$REP/5_route_drc.fresh.rpt" 2>/dev/null)"
head -12 "$REP/5_route_drc.fresh.rpt" 2>/dev/null
echo "---"
ls -lh "$RES/5_2_route.fresh.odb" 2>/dev/null
tail -6 "$R/work/runs/q0-timing/fresh-manual.log" 2>/dev/null
