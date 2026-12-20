#!/usr/bin/env bash
set -euo pipefail
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
D=/mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-final-a27b5603e810eaa5
P=/mnt/d/student-mini-v1-gpu-resign/work/orfs/reports/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-final-a27b5603e810eaa5
export STUDENT_MINI_ODB="$D/5_1_grt.odb"
export STUDENT_MINI_OUT="$D/5_2_route.antfresh.odb"
export STUDENT_MINI_DRC="$P/5_route_drc.antfresh.rpt"
export STUDENT_MINI_MAZE="$D/maze.antfresh.log"
export STUDENT_MINI_ANT="$P/drt_antennas.antfresh.log"
export STUDENT_MINI_MAX_LAYER=met4
export LD_PRELOAD=/usr/lib/x86_64-linux-gnu/libjemalloc.so.2
LOG="$R/logs/q0_drt_antfresh.log"
set +e
/usr/bin/time -v "$OPENROAD" -exit -no_splash -threads 1 "$R/integration/student-mini/detail_route_antenna_fresh.tcl" > "$LOG" 2>&1
CODE=$?
set -e
echo "exit=$CODE"
grep -E "STUDENT_MINI_DRT|Number of violations|Maximum resident|DRT-1231" "$LOG" | tail -10
