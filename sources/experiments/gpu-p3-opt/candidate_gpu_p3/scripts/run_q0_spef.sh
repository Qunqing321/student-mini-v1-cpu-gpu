#!/usr/bin/env bash
set -u
if [ "$#" -ne 2 ]; then
  echo "usage: $0 <odb> <spef>" >&2
  exit 2
fi
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
export STUDENT_MINI_LIBS="/home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib $R/work/macros/out/vortex_sp_64x128_w8/vortex_sp_64x128_w8_TT_1p8V_25C.lib"
export STUDENT_MINI_ODB="$1"
export STUDENT_MINI_SPEF="$2"
export STUDENT_MINI_PLATFORM_DIR=/home/qunqing/orfs-aabf2a/flow/platforms/sky130hd
exec /home/qunqing/openroad-deb/usr/bin/openroad -exit -no_splash -threads 2 \
  "$R/integration/student-mini/extract_spef_26q2.tcl"
