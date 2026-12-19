#!/usr/bin/env bash
set -u
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
CFG=$R/work/runs/q0-timing/config.mk
V=student-mini-gpu-block-timing-q0
RES=$R/work/orfs/results/sky130hd/vortex_physical_top_q0/$V
LOG=$R/work/runs/q0-timing/finish2.log
: > "$LOG"
cp "$RES/5_3_fillcell.odb" "$RES/5_route.odb"
cp "$RES/5_3_fillcell.sdc" "$RES/5_route.sdc"
for target in do-6_1_fill do-6_report; do
  make -C /home/qunqing/orfs-aabf2a/flow DESIGN_CONFIG="$CFG" FLOW_VARIANT="$V" \
    NUM_CORES=4 WORK_HOME="$R/work/orfs" OPENROAD_EXE="$R/scripts/openroad" \
    YOSYS_EXE=/home/qunqing/oss-cad-suite/bin/yosys COURSE_ROOT="$R" \
    "$target" >> "$LOG" 2>&1 || true
done
ls -lh "$RES/6_final.odb" "$RES/6_final.sdc" 2>/dev/null
tail -8 "$LOG"
