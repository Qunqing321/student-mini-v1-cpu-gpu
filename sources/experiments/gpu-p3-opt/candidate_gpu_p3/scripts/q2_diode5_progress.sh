#!/usr/bin/env bash
L=/mnt/d/student-mini-v1-gpu-resign/work/runs/q2-recovery/q2-diode-only5.log
tail -10 "$L"
echo "---"
grep -a -E 'STUDENT_MINI_DIODE_ONLY_(BEFORE|MID|AFTER)|Number of violations' "$L" | tail -8
echo "---"
ls -lh /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.diodeonly4.odb 2>/dev/null
