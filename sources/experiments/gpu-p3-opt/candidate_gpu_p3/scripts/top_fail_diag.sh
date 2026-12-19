#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
D=$R/work/runs/a09d73aadc72ed954a2cd12953fb18e9a1fb9b867c546d8396de0dc38a706582
echo "== run dir"
ls -lt "$D" | head -20
echo "== make.log tail"
tail -40 "$D/make.log" 2>/dev/null
echo "== run log tail"
tail -40 "$R/logs/run_top.log" 2>/dev/null
echo "== orfs logs"
find $R/work/orfs/logs/sky130hd/vortex_physical_top -maxdepth 2 -type f -printf '%TY-%Tm-%Td %TH:%TM %p\n' 2>/dev/null | sort | tail -12
