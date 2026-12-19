#!/usr/bin/env bash
# Corrected q0-pull chain: wait for the WSL make PID (539919) and the q2
# fresh DRT, then run the q0-pull recovery + 3-pass ECO.  (The earlier chain
# used the Windows PID from the shell tool, which is not a WSL PID.)
set -u
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
LOG="$R/work/runs/q0-pull/chain3.log"
exec >>"$LOG" 2>&1
stamp() { date '+%F %T'; }
echo "===== q0-pull chain3 start $(stamp)"
Q="$R/work/runs/q0-pull"
RES="$R/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-pull-q0"
REP="$R/work/orfs/reports/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-pull-q0"
STD="/home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib"
SP="$R/work/macros/out/vortex_sp_64x128_w8/vortex_sp_64x128_w8_TT_1p8V_25C.lib"

echo "[$(stamp)] waiting for q0-pull make 539919 and q2 fresh DRT"
while kill -0 539919 2>/dev/null || pgrep -f 'run_q2_fresh3.sh|detail_route_fresh.tcl' >/dev/null; do sleep 60; done
echo "[$(stamp)] both processes gone"
if [ ! -f "$RES/5_1_grt.odb" ]; then
  echo "[$(stamp)] q0-pull GRT missing; abort"
  exit 1
fi

echo "[$(stamp)] q0-pull fresh detailed route + antenna recovery"
/usr/bin/python3 "$R/scripts/run_block_recovery.py" \
  --run "$Q" --results "$RES" --reports "$REP" \
  --design vortex_physical_top_q0 --variant student-mini-gpu-block-pull-q0 \
  --expected-macros 8 --libs "$STD $SP" --rounds 12 \
  > "$Q/recovery.log" 2>&1 || { echo "[$(stamp)] q0-pull recovery failed"; exit 1; }
echo "[$(stamp)] q0-pull recovery done"

echo "[$(stamp)] q0-pull ECO"
/usr/bin/python3 "$R/scripts/run_block_eco.py" \
  --run "$Q" --results "$RES" --reports "$REP" \
  --design vortex_physical_top_q0 --variant student-mini-gpu-block-pull-q0 \
  --expected-macros 8 --libs "$STD $SP" --eco-passes 3 --rounds 12 \
  > "$Q/eco-run.log" 2>&1 || { echo "[$(stamp)] q0-pull ECO failed"; exit 1; }
echo "[$(stamp)] q0-pull ECO done"
echo "===== q0-pull chain3 done $(stamp)"
