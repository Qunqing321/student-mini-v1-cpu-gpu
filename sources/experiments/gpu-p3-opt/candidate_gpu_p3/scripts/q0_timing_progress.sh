#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
echo "== q0-timing recovery log"
tail -20 "$R/work/runs/q0-timing/recovery-from-base.log" 2>/dev/null
echo "== q0-timing route log"
L=$R/work/orfs/logs/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-timing-q0
ls -lt "$L" | head -6
tail -10 "$L/5_2_route.tmp.log" 2>/dev/null
echo "== procs"
ps -eo pid,etime,rss,args --sort=-rss | head -4
free -m | head -2
