#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
echo "== q0-timing antenna-from-fresh"
tail -20 "$R/work/runs/q0-timing/antenna-from-fresh.log" 2>/dev/null
echo "== q0-timing completion"
cat "$R/work/runs/q0-timing/completion.json" 2>/dev/null | head -30
echo
echo "== q0-timing results"
ls -lt $R/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-timing-q0 | head -10
echo "== procs"
ps -eo pid,etime,rss,args --sort=-rss | head -5
echo "== mem"
free -m | head -2
