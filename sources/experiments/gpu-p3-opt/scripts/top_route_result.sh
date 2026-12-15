#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
V=student-mini-gpu-final-43082aff9f3673b6
L=$R/work/orfs/logs/sky130hd/vortex_physical_top/$V
P=$R/work/orfs/reports/sky130hd/vortex_physical_top/$V
echo "== route log tail"
tail -25 "$R/work/runs/top-43082-route.log"
echo "== 5_2_route log"
tail -20 "$L/5_2_route.log" 2>/dev/null
echo "== drc reports"
ls -lt "$P" | head -8
for f in "$P"/*drc*; do [ -f "$f" ] && echo "$(grep -c 'violation type' "$f") $f"; done
echo "== odb"
ls -lh $R/work/orfs/results/sky130hd/vortex_physical_top/$V/5_2_route.odb $R/work/orfs/results/sky130hd/vortex_physical_top/$V/5_route.odb 2>/dev/null
