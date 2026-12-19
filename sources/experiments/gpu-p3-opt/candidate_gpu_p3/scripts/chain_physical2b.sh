#!/usr/bin/env bash
# Wait for q1 ECO (pattern-based) then run q2 blocked route + ECO.
set -u
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
LOG="$R/work/runs/physical-chain2b.log"
exec >>"$LOG" 2>&1
stamp() { date '+%F %T'; }
echo "===== chain2b start $(stamp)"

Q1RUN="$R/work/runs/3b5e548feab6024fa3bcf2408c1225b8cd008164a2534336b0fa4072c7f68bb5"
Q2RUN="$R/work/runs/q2-recovery"
Q2RES="$R/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2"
Q2REP="$R/work/orfs/reports/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2"
STD="/home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib"
DP="$R/work/macros/out/vortex_dp_80x64_w4/vortex_dp_80x64_w4_TT_1p8V_25C.lib"
SP="$R/work/macros/out/vortex_sp_32x256_w1/vortex_sp_32x256_w1_TT_1p8V_25C.lib"

echo "[$(stamp)] waiting for q1 ECO process"
while pgrep -f 'run_block_eco.py --run /mnt/d/student-mini-v1-gpu-resign/work/runs/3b5e548feab6024fa3bcf2408c1225b8cd008164a2534336b0fa4072c7f68bb5' >/dev/null 2>&1; do
  sleep 60
done
echo "[$(stamp)] q1 ECO process gone"
if ! grep -q '"status": "PLATFORM_PHYSICAL_ROUTE_STAGE_PASS"' "$Q1RUN/completion.json"; then
  echo "[$(stamp)] q1 completion is not PASS; stopping"; exit 1
fi
echo "[$(stamp)] q1 completion PASS"

echo "[$(stamp)] q2 fresh route from blocked GRT"
/usr/bin/python3 "$R/scripts/run_block_recovery.py" \
  --run "$Q2RUN" --results "$Q2RES" --reports "$Q2REP" \
  --design vortex_physical_top_q2 --variant student-mini-gpu-block-recovery-q2 \
  --expected-macros 17 --libs "$STD $DP $SP" --rounds 12 \
  > "$Q2RUN/recovery-blocked.log" 2>&1 || { echo "[$(stamp)] q2 route failed"; exit 1; }
echo "[$(stamp)] q2 route finished"

echo "[$(stamp)] q2 ECO"
/usr/bin/python3 "$R/scripts/run_block_eco.py" \
  --run "$Q2RUN" --results "$Q2RES" --reports "$Q2REP" \
  --design vortex_physical_top_q2 --variant student-mini-gpu-block-recovery-q2 \
  --expected-macros 17 --libs "$STD $DP $SP" --eco-passes 3 --rounds 12 \
  > "$Q2RUN/eco-run.log" 2>&1 || { echo "[$(stamp)] q2 ECO failed"; exit 1; }
echo "[$(stamp)] q2 ECO finished"
echo "===== chain2b done $(stamp)"
