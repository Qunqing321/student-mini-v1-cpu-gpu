#!/usr/bin/env bash
set -u
R=/mnt/d/student-mini-v1-gpu-resign
V=student-mini-gpu-block-timing-q0
RES=$R/work/orfs/results/sky130hd/vortex_physical_top_q0/$V
cp "$RES/5_3_fillcell.odb" "$RES/6_final.odb"
cp "$RES/5_2_route.sdc" "$RES/6_final.sdc"
ls -lh "$RES/6_final.odb" "$RES/6_final.sdc"
