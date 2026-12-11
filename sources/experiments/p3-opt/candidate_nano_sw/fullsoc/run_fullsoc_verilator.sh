#!/bin/bash
set -u
cd /mnt/d/student-mini-v1-cpu-gpu-build/fullsoc-verilator
/usr/bin/time -f 'WALL %e CPU %U RSS %M' ./obj/Vcpu_boundary_replay \
  > console.log 2> run.log
echo $? > run.exit
echo FULLSOC_VERILATOR_RUN_DONE
