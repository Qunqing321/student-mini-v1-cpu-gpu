#!/usr/bin/env bash
# Finish q2 from the fresh DRT route (original 5_1_grt with the 30 antenna
# diodes and legal net17509 guides).  Antenna rounds try diode-only first so
# they cannot re-introduce the macro-crossing met2 jumper.
set -u
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
Q="$R/work/runs/q2-recovery"
RES="$R/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2"
REP="$R/work/orfs/reports/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2"
STD="/home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib"
DP="$R/work/macros/out/vortex_dp_80x64_w4/vortex_dp_80x64_w4_TT_1p8V_25C.lib"
SP="$R/work/macros/out/vortex_sp_32x256_w1/vortex_sp_32x256_w1_TT_1p8V_25C.lib"
ROUTE="${1:-$RES/5_2_route.nodiodes3.odb}"
/usr/bin/python3 "$R/scripts/run_block_recovery.py" \
  --run "$Q" --results "$RES" --reports "$REP" \
  --design vortex_physical_top_q2 --variant student-mini-gpu-block-recovery-q2 \
  --expected-macros 17 --libs "$STD $DP $SP" \
  --route-odb "$ROUTE" --antenna-modes diode,default --rounds 12 \
  > "$Q/finish-fresh3.log" 2>&1
