#!/usr/bin/env bash
set -u
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
Q=$R/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2
export STUDENT_MINI_ODB="$Q/6_final.odb"
export STUDENT_MINI_OUT="$Q/6_final.skew3.odb"
export STUDENT_MINI_DRC="$R/work/runs/q2-skew3.drc.rpt"
export STUDENT_MINI_ANT="$R/work/runs/q2-skew3.ant.log"
exec /home/qunqing/openroad-deb/usr/bin/openroad -exit -no_splash -threads 2 \
  "$R/integration/student-mini/q2_clock_skew_eco3.tcl" \
  > "$R/work/runs/q2-skew3.log" 2>&1
