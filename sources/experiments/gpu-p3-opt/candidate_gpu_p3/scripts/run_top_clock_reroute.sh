#!/usr/bin/env bash
set -u
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
V=student-mini-gpu-final-43082aff9f3673b6
T=$R/work/orfs/results/sky130hd/vortex_physical_top/$V
export STUDENT_MINI_ODB="$T/6_final.odb"
export STUDENT_MINI_OUT="$T/6_final.clock.odb"
export STUDENT_MINI_DRC="$R/work/runs/top-clock-reroute.drc.rpt"
export STUDENT_MINI_ANT="$R/work/runs/top-clock-reroute.ant.log"
exec /home/qunqing/openroad-deb/usr/bin/openroad -exit -no_splash -threads 2 \
  "$R/integration/student-mini/top_clock_reroute.tcl" \
  > "$R/work/runs/top-clock-reroute.log" 2>&1
