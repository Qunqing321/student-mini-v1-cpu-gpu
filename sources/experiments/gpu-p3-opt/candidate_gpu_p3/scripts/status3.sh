#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
echo "== q0 pull GPL"
L=$R/work/orfs/logs/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-pull-q0/3_3_place_gp.tmp.log
grep -a "STUDENT_MINI_PULL" "$L" | tail -3
grep -a "Timing-driven iteration" "$L" | tail -2
tail -3 "$L"
echo "== q2 fresh"
Q=$R/work/runs/q2-recovery/q2-fresh3.log
tail -4 "$Q"
grep -a "STUDENT_MINI_DRT_ANTENNA\|Number of violations" "$Q" | tail -4
echo "== results"
ls -l $R/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-pull-q0/3_3_place_gp.odb 2>/dev/null
ls -l $R/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.nodiodes3.odb 2>/dev/null
echo "== mem"
free -m | head -2
ps -eo pid,etime,rss,args --sort=-rss | head -4
