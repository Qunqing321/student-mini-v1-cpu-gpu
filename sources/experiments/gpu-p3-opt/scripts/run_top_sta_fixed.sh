#!/usr/bin/env bash
set -u
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
V=student-mini-gpu-final-43082aff9f3673b6
T=$R/work/orfs/results/sky130hd/vortex_physical_top/$V
Q0=$R/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-shift-q0
Q1=$R/work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-3b5e548feab6024f
Q2=$R/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2
Q3=$R/work/orfs/results/sky130hd/vortex_physical_top_q3/student-mini-gpu-block-final-36cd905a95977457
export STUDENT_MINI_LIBS="/home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib $R/work/macros/out/vortex_sp_64x128_w8/vortex_sp_64x128_w8_TT_1p8V_25C.lib $R/work/macros/out/vortex_dp_80x64_w4/vortex_dp_80x64_w4_TT_1p8V_25C.lib $R/work/macros/out/vortex_sp_32x256_w1/vortex_sp_32x256_w1_TT_1p8V_25C.lib $R/work/macros/out/vortex_sp_32x1024_w4/vortex_sp_32x1024_w4_TT_1p8V_25C.lib"
export STUDENT_MINI_TOP_V="$T/6_final.ant.v"
export STUDENT_MINI_TOP_SPEF="$T/6_final.spef"
export STUDENT_MINI_SDC="$R/work/runs/top-fullchip-sta-fixed.sdc"
export STUDENT_MINI_TOP=vortex_physical_top
export STUDENT_MINI_REPORT="$R/work/runs/top-fullchip-sta-fixed.rpt"
export STUDENT_MINI_BLOCKS="vortex_physical_top_q0_inst $Q0/6_final.ant.v $Q0/6_final.spef vortex_physical_top_q1_inst $Q1/6_final.ant.v $Q1/6_final.spef vortex_physical_top_q2_inst $Q2/6_final.ant.v $Q2/6_final.spef vortex_physical_top_q3_inst $Q3/6_final.ant.v $Q3/6_final.spef"
exec /home/qunqing/openroad-deb/usr/bin/sta -exit "$R/integration/student-mini/gpu_fullchip_sta.tcl" \
  > "$R/work/runs/top-fullchip-sta-fixed.log" 2>&1
