#!/usr/bin/env bash
set -u
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
V=student-mini-gpu-final-43082aff9f3673b6
D=$R/work/orfs/results/sky130hd/vortex_physical_top/$V
LIBS="/home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib $R/work/macros/out/vortex_sp_64x128_w8/vortex_sp_64x128_w8_TT_1p8V_25C.lib $R/work/macros/out/vortex_dp_80x64_w4/vortex_dp_80x64_w4_TT_1p8V_25C.lib $R/work/macros/out/vortex_sp_32x256_w1/vortex_sp_32x256_w1_TT_1p8V_25C.lib $R/work/macros/out/vortex_sp_32x1024_w4/vortex_sp_32x1024_w4_TT_1p8V_25C.lib"
for f in $LIBS; do
  if [ ! -f "$f" ]; then echo "MISSING $f"; exit 1; fi
done
export STUDENT_MINI_LIBS="$LIBS"
export STUDENT_MINI_ODB="$D/6_final.odb"
export STUDENT_MINI_SPEF="$D/6_final.spef"
export STUDENT_MINI_PLATFORM_DIR=/home/qunqing/orfs-aabf2a/flow/platforms/sky130hd
exec "$R/scripts/openroad" -exit -no_splash -threads 2 "$R/integration/student-mini/extract_spef_26q2.tcl" \
  > "$R/work/runs/top-43082-spef.log" 2>&1
