#!/usr/bin/env bash
# usage: run_antenna_round.sh <run-dir> <result-dir> <report-dir> <round> [mode]
set -euo pipefail
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
W="$1"; D="$2"; P="$3"; N="$4"; MODE="${5:-}"
export STUDENT_MINI_ODB="$D/5_2_route.odb"
SUFFIX="${MODE:+-$MODE}"
export STUDENT_MINI_OUT="$D/5_2_route.antenna${N}${SUFFIX}.odb"
export STUDENT_MINI_ANTENNA_MODE="$MODE"
export STUDENT_MINI_MAX_LAYER=met4
export STUDENT_MINI_DRC="$P/5_route_drc.antenna${N}${SUFFIX}.rpt"
export STUDENT_MINI_ANT="$P/drt_antennas.antenna${N}${SUFFIX}.log"
export LD_PRELOAD=/usr/lib/x86_64-linux-gnu/libjemalloc.so.2
LOG="$W/antenna${N}.log"
set +e
SCRIPT="${ANTENNA_SCRIPT:-$R/integration/student-mini/antenna_round.tcl}"
/usr/bin/time -v "$OPENROAD" -exit -no_splash -threads 1 "$SCRIPT" > "$LOG" 2>&1
CODE=$?
set -e
echo "exit=$CODE"
grep -E "STUDENT_MINI_ANTENNA|Number of violations|Maximum resident" "$LOG" | tail -8
