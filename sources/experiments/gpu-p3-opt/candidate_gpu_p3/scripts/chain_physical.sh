#!/usr/bin/env bash
# Serial physical chain: q0 ECO -> q1 recovery -> q1 ECO -> q2 route -> q2 ECO.
# One OpenROAD job at a time (15 GiB host).
set -u
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
LOG="$R/work/runs/physical-chain.log"
exec >>"$LOG" 2>&1
stamp() { date '+%F %T'; }
echo "===== chain start $(stamp)"

Q0RUN="$R/work/runs/q0-shift"
Q0RES="$R/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-shift-q0"
Q0REP="$R/work/orfs/reports/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-shift-q0"
Q0LIB="/home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib"

Q1RUN="$R/work/runs/3b5e548feab6024fa3bcf2408c1225b8cd008164a2534336b0fa4072c7f68bb5"
Q1RES="$R/work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-3b5e548feab6024f"
Q1REP="$R/work/orfs/reports/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-3b5e548feab6024f"

Q2RUN="$R/work/runs/q2-recovery"
Q2RES="$R/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2"
Q2REP="$R/work/orfs/reports/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2"

echo "[$(stamp)] waiting for q0-shift recovery"
while pgrep -f 'run_block_recovery.py --run work/runs/q0-shift' >/dev/null 2>&1; do sleep 120; done
if [ ! -f "$Q0RUN/completion.json" ]; then
  echo "[$(stamp)] q0-shift has no completion.json; stopping"; exit 1
fi
echo "[$(stamp)] q0-shift recovery finished"

echo "[$(stamp)] q0 ECO"
/usr/bin/python3 "$R/scripts/run_block_eco.py" \
  --run "$Q0RUN" --results "$Q0RES" --reports "$Q0REP" \
  --design vortex_physical_top_q0 --variant student-mini-gpu-block-shift-q0 \
  --expected-macros 8 --libs "$Q0LIB" --eco-passes 3 --rounds 12 \
  > "$Q0RUN/eco-run.log" 2>&1 || { echo "[$(stamp)] q0 ECO failed"; exit 1; }
echo "[$(stamp)] q0 ECO finished"

echo "[$(stamp)] q1 recovery from pass-1 eco-base"
/usr/bin/python3 "$R/scripts/run_block_recovery.py" \
  --run "$Q1RUN" --results "$Q1RES" --reports "$Q1REP" \
  --design vortex_physical_top_q1 --variant student-mini-gpu-block-final-3b5e548feab6024f \
  --expected-macros 8 --libs "$Q0LIB" \
  --route-odb "$Q1RES/5_2_route.eco-base.odb" --rounds 12 \
  > "$Q1RUN/recovery-pass1.log" 2>&1 || { echo "[$(stamp)] q1 recovery failed"; exit 1; }
echo "[$(stamp)] q1 recovery finished"

echo "[$(stamp)] q1 ECO from recovered route"
cp -f "$Q1RES/5_2_route.eco-base.odb" "$Q1RES/5_2_route.eco-base.pass1.odb"
[ -f "$Q1RES/5_2_route.before-eco1.odb" ] && cp -f "$Q1RES/5_2_route.before-eco1.odb" "$Q1RES/5_2_route.before-eco1.orig.odb"
cp -f "$Q1RES/5_2_route.odb" "$Q1RES/5_2_route.eco-base.odb"
/usr/bin/python3 "$R/scripts/run_block_eco.py" \
  --run "$Q1RUN" --results "$Q1RES" --reports "$Q1REP" \
  --design vortex_physical_top_q1 --variant student-mini-gpu-block-final-3b5e548feab6024f \
  --expected-macros 8 --libs "$Q0LIB" --eco-passes 3 --rounds 12 \
  > "$Q1RUN/eco-run2.log" 2>&1 || { echo "[$(stamp)] q1 ECO failed"; exit 1; }
echo "[$(stamp)] q1 ECO finished"

echo "[$(stamp)] q2 fresh route from blocked GRT"
/usr/bin/python3 "$R/scripts/run_block_recovery.py" \
  --run "$Q2RUN" --results "$Q2RES" --reports "$Q2REP" \
  --design vortex_physical_top_q2 --variant student-mini-gpu-block-recovery-q2 \
  --expected-macros 17 --libs "$Q0LIB" --rounds 12 \
  > "$Q2RUN/recovery-blocked.log" 2>&1 || { echo "[$(stamp)] q2 route failed"; exit 1; }
echo "[$(stamp)] q2 route finished"

echo "[$(stamp)] q2 ECO"
/usr/bin/python3 "$R/scripts/run_block_eco.py" \
  --run "$Q2RUN" --results "$Q2RES" --reports "$Q2REP" \
  --design vortex_physical_top_q2 --variant student-mini-gpu-block-recovery-q2 \
  --expected-macros 17 --libs "$Q0LIB" --eco-passes 3 --rounds 12 \
  > "$Q2RUN/eco-run.log" 2>&1 || { echo "[$(stamp)] q2 ECO failed"; exit 1; }
echo "[$(stamp)] q2 ECO finished"
echo "===== chain done $(stamp)"
