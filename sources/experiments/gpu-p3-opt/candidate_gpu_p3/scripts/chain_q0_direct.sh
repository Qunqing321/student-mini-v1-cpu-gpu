#!/usr/bin/env bash
# After the q0-pull GRT finishes: preserve that result, apply the direct
# queue-flop pull to the 3_3_place_gp database, and rerun placement/CTS/GRT.
# The direct pull moves every dcache core_rsp_queue capture flop to its D-net
# driver (the SRAM-side mux), including buffer_r[39] which the single-fanout
# hook left at x~2.55 mm.
set -u
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
LOG="$R/work/runs/q0-pull/chain-direct.log"
exec >>"$LOG" 2>&1
stamp() { date '+%F %T'; }
echo "===== q0 direct chain start $(stamp)"
Q="$R/work/runs/q0-pull"
RES="$R/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-pull-q0"
echo "[$(stamp)] waiting for q0-pull GRT make 539919"
while kill -0 539919 2>/dev/null; do sleep 60; done
echo "[$(stamp)] q0-pull GRT make gone"
if [ ! -f "$RES/5_1_grt.odb" ]; then
  echo "[$(stamp)] 5_1_grt.odb missing; abort"
  exit 1
fi
cp -f "$RES/5_1_grt.odb" "$RES/5_1_grt.pull23.odb"
echo "[$(stamp)] preserved pull23 GRT"
export STUDENT_MINI_ODB="$RES/3_3_place_gp.odb"
export STUDENT_MINI_OUT="$RES/3_3_place_gp.direct.odb"
export STUDENT_MINI_PULL_PATTERN='*dcache*core_rsp_queue*'
export LD_PRELOAD=/usr/lib/x86_64-linux-gnu/libjemalloc.so.2
export PATH=/usr/bin:/bin
"$R/scripts/openroad" -exit -no_splash -threads 2 \
  "$R/integration/student-mini/q0_direct_pull.tcl" > "$Q/direct-pull.log" 2>&1 \
  || { echo "[$(stamp)] direct pull failed"; exit 1; }
echo "[$(stamp)] direct pull done"
cp -f "$RES/3_3_place_gp.direct.odb" "$RES/3_3_place_gp.odb"
touch "$RES/3_3_place_gp.odb"
echo "[$(stamp)] rerun GRT from direct-pull GPL"
make -C /home/qunqing/orfs-aabf2a/flow \
  DESIGN_CONFIG="$Q/config.mk" FLOW_VARIANT=student-mini-gpu-block-pull-q0 \
  NUM_CORES=8 WORK_HOME="$R/work/orfs" OPENROAD_EXE="$R/scripts/openroad" \
  YOSYS_EXE=/home/qunqing/oss-cad-suite/bin/yosys COURSE_ROOT="$R" \
  GDS_FINAL_FILE= grt > "$Q/grt-direct.log" 2>&1 \
  || { echo "[$(stamp)] direct GRT failed"; exit 1; }
echo "[$(stamp)] direct GRT done"
echo "===== q0 direct chain done $(stamp)"
