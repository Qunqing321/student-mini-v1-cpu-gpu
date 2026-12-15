#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
Q=$R/work/runs/q0-timing
echo "== antenna-from-fresh log"
tail -50 "$Q/antenna-from-fresh.log" 2>/dev/null
echo "== run dir"
ls -lt "$Q" | head -14
echo "== results"
ls -lt $R/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-timing-q0 | head -10
echo "== completion"
cat "$Q/completion.json" 2>/dev/null | head -25
echo "== procs"
ps -eo pid,etime,rss,args --sort=-rss | head -4
free -m | head -2
