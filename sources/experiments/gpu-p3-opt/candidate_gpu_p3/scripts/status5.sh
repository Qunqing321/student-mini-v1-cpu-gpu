#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
echo "== q2 finish"
L=$R/work/runs/q2-recovery/finish-fresh3.log
tail -20 "$L" 2>/dev/null
echo "== q2 results"
ls -lt $R/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/ | head -8
echo "== q0 grt"
G=$R/work/orfs/logs/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-timing-q0/5_1_grt.tmp.log
tail -4 "$G" 2>/dev/null
echo "== mem"
free -m | head -2
ps -eo pid,etime,rss,args --sort=-rss | head -4
