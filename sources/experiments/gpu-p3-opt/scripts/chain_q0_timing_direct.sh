#!/usr/bin/env bash
# Last q0 timing attempt: start from the timing-driven placement (q0-timing,
# GRT r2r -0.568), apply the direct queue-flop pull to its 3_3_place_gp
# database, and rerun placement/CTS/GRT.  The q0-pull variant's GPL was worse
# (repair WNS -2.091), so the q0-timing placement is the better base.
set -u
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
LOG="$R/work/runs/q0-timing/direct-chain.log"
exec >>"$LOG" 2>&1
stamp() { date '+%F %T'; }
echo "===== q0 timing-direct chain start $(stamp)"
Q="$R/work/runs/q0-timing"
RES="$R/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-timing-q0"
echo "[$(stamp)] waiting for q2 diode-only pid 553913"
while kill -0 553913 2>/dev/null; do sleep 60; done
echo "[$(stamp)] q2 diode-only gone"
if [ ! -f "$RES/3_3_place_gp.odb" ]; then
  echo "[$(stamp)] q0-timing 3_3_place_gp.odb missing; abort"
  exit 1
fi
cp -f "$RES/5_1_grt.odb" "$RES/5_1_grt.base.odb" 2>/dev/null || true
echo "[$(stamp)] preserved base GRT"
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
echo "[$(stamp)] rerun GRT from timing-direct GPL"
make -C /home/qunqing/orfs-aabf2a/flow \
  DESIGN_CONFIG="$Q/config.mk" FLOW_VARIANT=student-mini-gpu-block-timing-q0 \
  NUM_CORES=8 WORK_HOME="$R/work/orfs" OPENROAD_EXE="$R/scripts/openroad" \
  YOSYS_EXE=/home/qunqing/oss-cad-suite/bin/yosys COURSE_ROOT="$R" \
  GDS_FINAL_FILE= grt > "$Q/grt-direct.log" 2>&1 \
  || { echo "[$(stamp)] direct GRT failed"; exit 1; }
echo "[$(stamp)] direct GRT done"
# r2r report on the new GRT image
"$R/scripts/openroad" -exit -no_splash -threads 2 \
  "$R/integration/student-mini/q0_timing_grt_check.tcl" > "$Q/grt-direct-r2r.log" 2>&1 || true
echo "[$(stamp)] r2r report done"
echo "===== q0 timing-direct chain done $(stamp)"
