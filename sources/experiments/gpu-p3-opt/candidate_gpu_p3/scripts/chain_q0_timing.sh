#!/usr/bin/env bash
# Wait for q2 recovery, then route/ECO the q0 timing-driven placement variant.
set -u
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
LOG="$R/work/runs/q0-timing/chain.log"
exec >>"$LOG" 2>&1
stamp() { date '+%F %T'; }
echo "===== q0-timing chain start $(stamp)"

Q="$R/work/runs/q0-timing"
RES="$R/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-timing-q0"
REP="$R/work/orfs/reports/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-timing-q0"
STD="/home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib"
SP="$R/work/macros/out/vortex_sp_64x128_w8/vortex_sp_64x128_w8_TT_1p8V_25C.lib"

echo "[$(stamp)] waiting for q2 recovery pid 515443"
while kill -0 515443 2>/dev/null; do sleep 60; done
echo "[$(stamp)] q2 recovery process gone"

echo "[$(stamp)] q0-timing fresh route/recovery"
/usr/bin/python3 "$R/scripts/run_block_recovery.py" \
  --run "$Q" --results "$RES" --reports "$REP" \
  --design vortex_physical_top_q0 --variant student-mini-gpu-block-timing-q0 \
  --expected-macros 8 --libs "$STD $SP" --rounds 12 \
  > "$Q/recovery.log" 2>&1 || { echo "[$(stamp)] q0-timing route failed"; exit 1; }
echo "[$(stamp)] q0-timing route finished"

echo "[$(stamp)] q0-timing ECO"
/usr/bin/python3 "$R/scripts/run_block_eco.py" \
  --run "$Q" --results "$RES" --reports "$REP" \
  --design vortex_physical_top_q0 --variant student-mini-gpu-block-timing-q0 \
  --expected-macros 8 --libs "$STD $SP" --eco-passes 3 --rounds 12 \
  > "$Q/eco-run.log" 2>&1 || { echo "[$(stamp)] q0-timing ECO failed"; exit 1; }
echo "[$(stamp)] q0-timing ECO finished"
echo "===== q0-timing chain done $(stamp)"
