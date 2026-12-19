#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
echo "== run_top.log"
tail -20 "$R/logs/run_top.log" 2>/dev/null
echo "== run dir"
D=$(ls -td $R/work/runs/* | head -1)
echo "$D"
tail -30 "$D/make.log" 2>/dev/null
echo "== orfs logs"
L=$R/work/orfs/logs/sky130hd/vortex_physical_top/student-mini-gpu-final-7813bda8213a8702
ls -lt "$L" | head -8
tail -20 "$L/5_1_grt.tmp.log" 2>/dev/null
echo "== mem"
free -m | head -2
