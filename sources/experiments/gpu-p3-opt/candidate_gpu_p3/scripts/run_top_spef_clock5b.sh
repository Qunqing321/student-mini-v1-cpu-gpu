#!/usr/bin/env bash
set -u
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
V=student-mini-gpu-final-43082aff9f3673b6
T=$R/work/orfs/results/sky130hd/vortex_physical_top/$V
export STUDENT_MINI_LIBS="/home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib $R/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-shift-q0/vortex_physical_top_q0_typ.lib $R/work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-3b5e548feab6024f/vortex_physical_top_q1_typ.lib $R/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/vortex_physical_top_q2_typ.lib $R/work/orfs/results/sky130hd/vortex_physical_top_q3/student-mini-gpu-block-final-36cd905a95977457/vortex_physical_top_q3_typ.lib"
export STUDENT_MINI_ODB="$T/6_final.clock5b.odb"
export STUDENT_MINI_SPEF="$T/6_final.clock5b.spef"
export STUDENT_MINI_PLATFORM_DIR=/home/qunqing/orfs-aabf2a/flow/platforms/sky130hd
exec /home/qunqing/openroad-deb/usr/bin/openroad -exit -no_splash -threads 2 \
  "$R/integration/student-mini/extract_spef_26q2.tcl"
