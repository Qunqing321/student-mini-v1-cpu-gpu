#!/usr/bin/env bash
set -u
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
Q=$R/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2
REP=$R/work/orfs/reports/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2
export STUDENT_MINI_ODB="$Q/5_2_route.diodeonly3.odb"
export STUDENT_MINI_OUT="$Q/5_2_route.diodeonly4.odb"
export STUDENT_MINI_DRC="$REP/5_route_drc.diodeonly4.rpt"
export STUDENT_MINI_ANT="$REP/drt_antennas.diodeonly4.log"
export STUDENT_MINI_MAX_LAYER=met4
export LD_PRELOAD=/usr/lib/x86_64-linux-gnu/libjemalloc.so.2
export PATH=/usr/bin:/bin
exec "$R/scripts/openroad" -exit -no_splash -threads 2 \
  "$R/integration/student-mini/q2_diode_only.tcl" \
  > "$R/work/runs/q2-recovery/q2-diode-only5.log" 2>&1
