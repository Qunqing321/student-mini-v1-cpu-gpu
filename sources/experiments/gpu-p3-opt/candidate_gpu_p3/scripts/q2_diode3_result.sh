#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
L=$R/work/runs/q2-recovery/q2-diode-only3.log
echo "== tail"
tail -12 "$L"
echo "== key"
grep -a -E "STUDENT_MINI|Number of violations|ANT-" "$L" | tail -12
echo "== drc"
D=$R/work/orfs/reports/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_route_drc.diodeonly2.rpt
if [ -f "$D" ]; then echo "count $(grep -c 'violation type' "$D")"; head -8 "$D"; else echo missing; fi
echo "== odb"
ls -lh $R/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.diodeonly2.odb 2>/dev/null
