#!/usr/bin/env bash
set -euo pipefail
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
W="$R/work/runs/3b5e548feab6024fa3bcf2408c1225b8cd008164a2534336b0fa4072c7f68bb5"
D="$R/work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-3b5e548feab6024f"
P="$R/work/orfs/reports/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-3b5e548feab6024f"
export STUDENT_MINI_ODB="$D/5_2_route.odb"
export STUDENT_MINI_OUT="$D/5_2_route.antenna2.odb"
export STUDENT_MINI_ANTENNA_MODE=""
export STUDENT_MINI_MAX_LAYER=met4
export STUDENT_MINI_DRC="$P/5_route_drc.antenna2.rpt"
export STUDENT_MINI_ANT="$P/drt_antennas.antenna2.log"
export LD_PRELOAD=/usr/lib/x86_64-linux-gnu/libjemalloc.so.2
/usr/bin/time -v "$OPENROAD" -exit -no_splash -threads 1 "$R/integration/student-mini/antenna_round.tcl" > "$W/antenna2-manual.log" 2>&1
echo "exit=$?"
grep -E "STUDENT_MINI_ANTENNA|violations|Maximum resident" "$W/antenna2-manual.log" | tail -10
