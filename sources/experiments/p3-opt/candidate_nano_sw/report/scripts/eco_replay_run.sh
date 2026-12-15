#!/bin/bash
set -u
cd /mnt/e/routed10_eco_replay
rm -rf out-eco-full
mkdir -p out-eco-full
/usr/bin/time -f 'WALL %e CPU %U RSS %M' ./obj_clean_ni/Vtrace_dut /mnt/d/student-mini-v1-cpu-gpu-build/nanosw-boundary-ref-trace/port-trace.txt out-eco-full > run-eco-full.log 2>&1
echo $? > run-eco-full.exit
echo ECO_FULL_REPLAY_DONE
