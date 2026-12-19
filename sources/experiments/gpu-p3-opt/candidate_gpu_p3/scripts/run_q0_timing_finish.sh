#!/usr/bin/env bash
set -u
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
CFG=$R/work/runs/q0-timing/config.mk
V=student-mini-gpu-block-timing-q0
LOG=$R/work/runs/q0-timing/finish.log
: > "$LOG"
for target in do-5_3_fillcell do-6_1_fill; do
  make -C /home/qunqing/orfs-aabf2a/flow DESIGN_CONFIG="$CFG" FLOW_VARIANT="$V" \
    NUM_CORES=4 WORK_HOME="$R/work/orfs" OPENROAD_EXE="$R/scripts/openroad" \
    YOSYS_EXE=/home/qunqing/oss-cad-suite/bin/yosys COURSE_ROOT="$R" \
    "$target" >> "$LOG" 2>&1 || { echo "FAILED $target"; tail -20 "$LOG"; exit 1; }
done
make -C /home/qunqing/orfs-aabf2a/flow DESIGN_CONFIG="$CFG" FLOW_VARIANT="$V" \
  NUM_CORES=4 WORK_HOME="$R/work/orfs" OPENROAD_EXE="$R/scripts/openroad" \
  YOSYS_EXE=/home/qunqing/oss-cad-suite/bin/yosys COURSE_ROOT="$R" \
  do-6_report >> "$LOG" 2>&1 || true
ls -lh "$R/work/orfs/results/sky130hd/vortex_physical_top_q0/$V/6_final.odb" \
       "$R/work/orfs/results/sky130hd/vortex_physical_top_q0/$V/6_final.sdc" 2>/dev/null
tail -5 "$LOG"
