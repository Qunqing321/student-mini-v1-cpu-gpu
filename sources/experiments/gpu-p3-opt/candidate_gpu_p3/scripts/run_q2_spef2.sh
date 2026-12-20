#!/usr/bin/env bash
set -u
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
Q=$R/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2
export STUDENT_MINI_LIBS="/home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib $R/work/macros/out/vortex_dp_80x64_w4/vortex_dp_80x64_w4_TT_1p8V_25C.lib $R/work/macros/out/vortex_sp_32x256_w1/vortex_sp_32x256_w1_TT_1p8V_25C.lib"
export STUDENT_MINI_ODB="$Q/6_final.buseco2.odb"
export STUDENT_MINI_SPEF="$Q/6_final.buseco2.spef"
export STUDENT_MINI_PLATFORM_DIR=/home/qunqing/orfs-aabf2a/flow/platforms/sky130hd
exec /home/qunqing/openroad-deb/usr/bin/openroad -exit -no_splash -threads 2 \
  "$R/integration/student-mini/extract_spef_26q2.tcl"
