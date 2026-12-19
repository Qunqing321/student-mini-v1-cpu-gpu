#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
echo "== q0 timing GRT"
tail -10 "$R/work/runs/q0-timing/grt.log" 2>/dev/null
ls -lt "$R/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-timing-q0" 2>/dev/null | head -5
echo "== q2 route"
tail -8 "$R/work/runs/q2-recovery/recovery-outwardonly2.log" 2>/dev/null
echo "== procs"
ps -eo pid,etime,rss,args --sort=-rss | head -5
echo "== mem"
free -m | head -2
