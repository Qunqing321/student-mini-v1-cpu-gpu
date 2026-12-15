#!/usr/bin/env bash
set -euo pipefail
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
cd "$ORFS"
for b in q2_UL q3_UR; do
  echo "=== $b"
  make DESIGN_CONFIG="$R/work/blocks/$b/config.mk" FLOW_VARIANT="smoke-$b" \
    WORK_HOME="$R/work/orfs-smoke-$b" NUM_CORES=2 \
    OPENROAD_EXE="$R/scripts/openroad" \
    YOSYS_EXE=/home/qunqing/oss-cad-suite/bin/yosys GDS_FINAL_FILE= floorplan \
    > "$R/logs/orfs_${b}_smoke.log" 2>&1
  echo "exit=$?"
  tail -5 "$R/logs/orfs_${b}_smoke.log"
done
