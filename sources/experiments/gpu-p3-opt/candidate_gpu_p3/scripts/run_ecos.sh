#!/usr/bin/env bash
set -euo pipefail
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
STD=/home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
Q0=$R/work/runs/a27b5603e810eaa5852830165efeb057cac2e2422078100d61c8e975daf878b3
Q1=$R/work/runs/3b5e548feab6024fa3bcf2408c1225b8cd008164a2534336b0fa4072c7f68bb5
Q3=$R/work/runs/36cd905a959774577943cfc2d4d3da5766b6619e0dbc5a6a92e8f236d2e46817
Q0R=$R/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-final-a27b5603e810eaa5
Q1R=$R/work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-3b5e548feab6024f
Q3R=$R/work/orfs/results/sky130hd/vortex_physical_top_q3/student-mini-gpu-block-final-36cd905a95977457
Q0P=$R/work/orfs/reports/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-final-a27b5603e810eaa5
Q1P=$R/work/orfs/reports/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-3b5e548feab6024f
Q3P=$R/work/orfs/reports/sky130hd/vortex_physical_top_q3/student-mini-gpu-block-final-36cd905a95977457
case "${1:-}" in
  q0)
    /usr/bin/python3 "$R/scripts/run_block_eco.py" --run "$Q0" --results "$Q0R" --reports "$Q0P" \
      --design vortex_physical_top_q0 --variant student-mini-gpu-block-final-a27b5603e810eaa5 \
      --expected-macros 8 --libs "$STD $R/work/macros/out/vortex_sp_64x128_w8/vortex_sp_64x128_w8_TT_1p8V_25C.lib" \
      --eco-passes 3 --rounds 8
    ;;
  q1)
    /usr/bin/python3 "$R/scripts/run_block_eco.py" --run "$Q1" --results "$Q1R" --reports "$Q1P" \
      --design vortex_physical_top_q1 --variant student-mini-gpu-block-final-3b5e548feab6024f \
      --expected-macros 8 --libs "$STD $R/work/macros/out/vortex_sp_64x128_w8/vortex_sp_64x128_w8_TT_1p8V_25C.lib" \
      --eco-passes 3 --rounds 8
    ;;
  q3)
    /usr/bin/python3 "$R/scripts/run_block_eco.py" --run "$Q3" --results "$Q3R" --reports "$Q3P" \
      --design vortex_physical_top_q3 --variant student-mini-gpu-block-final-36cd905a95977457 \
      --expected-macros 4 --libs "$STD $R/work/macros/out/vortex_sp_32x1024_w4/vortex_sp_32x1024_w4_TT_1p8V_25C.lib" \
      --eco-passes 3 --rounds 8
    ;;
  q2)
    /usr/bin/python3 "$R/scripts/run_block_eco.py" --run "$R/work/runs/q2-recovery" \
      --results "$R/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2" \
      --reports "$R/work/orfs/reports/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2" \
      --design vortex_physical_top_q2 --variant student-mini-gpu-block-recovery-q2 \
      --expected-macros 17 \
      --libs "$STD $R/work/macros/out/vortex_dp_80x64_w4/vortex_dp_80x64_w4_TT_1p8V_25C.lib $R/work/macros/out/vortex_sp_32x256_w1/vortex_sp_32x256_w1_TT_1p8V_25C.lib" \
      --eco-passes 3 --rounds 8
    ;;
  *) echo "usage: $0 q0|q1|q2|q3" >&2; exit 2 ;;
esac
