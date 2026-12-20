#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
echo "== q0 route =="
tail -6 "$R/work/runs/q0-timing/recovery.log" 2>/dev/null
echo "== q2 odbs =="
ls -lh "$R/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/" | grep -E '5_1_grt|5_2_route' 
echo "== mem =="
free -m | head -2
ps -eo pid,etime,rss,args --sort=-rss | head -3
