#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
echo "== q0 grt"
L=$R/work/orfs/logs/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-pull-q0/5_1_grt.tmp.log
tail -5 "$L" 2>/dev/null
ls -l $R/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-pull-q0/5_1_grt.odb 2>/dev/null
echo "== q2 diode"
tail -12 $R/work/runs/q2-recovery/q2-diode-only2.log 2>/dev/null
echo "== chain direct"
tail -8 $R/work/runs/q0-pull/chain-direct.log 2>/dev/null
echo "== mem"
free -m | head -2
ps -eo pid,etime,rss,args --sort=-rss | head -4
