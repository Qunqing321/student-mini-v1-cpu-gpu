#!/usr/bin/env bash
set -euo pipefail
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
D="$1"
LIBS="$2"
export STUDENT_MINI_LIBS="$LIBS"
export STUDENT_MINI_ODB="$D/6_final.odb"
export STUDENT_MINI_SPEF="$D/6_final.spef"
export STUDENT_MINI_PLATFORM_DIR=/home/qunqing/orfs-aabf2a/flow/platforms/sky130hd
LOG="$R/logs/extract_spef.log"
/usr/bin/time -v "$OPENROAD" -exit -no_splash -threads 2 "$R/integration/student-mini/extract_spef_26q2.tcl" > "$LOG" 2>&1
echo exit=$?
tail -5 "$LOG"
ls -lh "$D/6_final.spef"
