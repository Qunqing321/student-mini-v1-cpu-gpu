#!/usr/bin/env bash
set -u
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
V=student-mini-gpu-final-43082aff9f3673b6
T=$R/work/orfs/results/sky130hd/vortex_physical_top/$V
export STUDENT_MINI_ODB="$T/6_final.clock5.odb"
export STUDENT_MINI_OUT="$T/6_final.clock5c.odb"
export STUDENT_MINI_DRC="$R/work/runs/top-clk112-m5.drc.rpt"
export STUDENT_MINI_ANT="$R/work/runs/top-clk112-m5.ant.log"
export STUDENT_MINI_GUIDE="$R/work/runs/clk112.m5b.guide"
exec /home/qunqing/openroad-deb/usr/bin/openroad -exit -no_splash -threads 2 \
  "$R/integration/student-mini/top_clk112_m5.tcl" \
  > "$R/work/runs/top-clk112-m5.log" 2>&1
