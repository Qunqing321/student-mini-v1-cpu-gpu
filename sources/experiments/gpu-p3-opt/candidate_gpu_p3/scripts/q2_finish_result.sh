#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
Q=$R/work/runs/q2-recovery
echo "== finish log"
tail -40 "$Q/finish-fresh3.log" 2>/dev/null
echo "== completion"
cat "$Q/completion.json" 2>/dev/null
echo
echo "== q2 results"
ls -lt $R/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/ | head -12
echo "== q0 grt"
G=$R/work/orfs/logs/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-timing-q0/5_1_grt.tmp.log
tail -4 "$G" 2>/dev/null
ls -l $R/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-timing-q0/5_1_grt.odb 2>/dev/null
echo "== mem"
free -m | head -2
ps -eo pid,etime,rss,args --sort=-rss | head -4
