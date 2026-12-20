#!/usr/bin/env bash
set -u
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
Q=$R/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-shift-q0
export STUDENT_MINI_ODB="$Q/6_final.odb"
export STUDENT_MINI_OUT="$Q/6_final.bus.odb"
export STUDENT_MINI_DRC="$R/work/runs/q0-bus-reroute.drc.rpt"
export STUDENT_MINI_ANT="$R/work/runs/q0-bus-reroute.ant.log"
exec /home/qunqing/openroad-deb/usr/bin/openroad -exit -no_splash -threads 2 \
  "$R/integration/student-mini/q0_critical_bus_reroute.tcl" \
  > "$R/work/runs/q0-bus-reroute.log" 2>&1
