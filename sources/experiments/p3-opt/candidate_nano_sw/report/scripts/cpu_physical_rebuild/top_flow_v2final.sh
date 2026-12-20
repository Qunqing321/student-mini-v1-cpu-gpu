#!/usr/bin/env bash
# Run the v2final CPU top ORFS route (route) or finish (finish) stage.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORK="${CPU_PHYS_WORK:-${WORK:-$HERE/../cpu_physical_rebuild_work}}"
FLOW="${ORFS_FLOW:-/home/qunqing/OpenROAD-flow-scripts/flow}"
OPENROAD="${OPENROAD:-/home/qunqing/openroad-deb/usr/bin/openroad}"
YOSYS="${YOSYS:-/home/qunqing/oss-cad-suite/bin/yosys}"
CFG="$WORK/top_config.mk"
[ -f "$CFG" ] || { echo "missing generated config $CFG (run rebuild through main entry)" >&2; exit 2; }
export PATH="$(dirname "$OPENROAD"):$(dirname "$YOSYS"):/home/qunqing/venv312/bin:/home/qunqing/hosttools/root/usr/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export YOSYS_EXE="$YOSYS"
export OPENROAD_EXE="$OPENROAD"
STAGE="${1:-route}"
cd "$FLOW"
if [ "$STAGE" = "route" ]; then
  make DESIGN_CONFIG="$CFG" FLOW_VARIANT=v2final NUM_CORES=2 OPENROAD_EXE="$OPENROAD_EXE" YOSYS_EXE="$YOSYS_EXE" > "$WORK/top-v2final.log" 2>&1
  echo $? > "$WORK/top-v2final.exit"
elif [ "$STAGE" = "finish" ]; then
  R="results/sky130hd/cpu_student_mini_physical_top_asic/v2final"
  rm -f "$R"/5_3_fillcell.odb "$R"/6_1_fill.odb "$R"/6_final.def "$R"/6_final.odb "$R"/6_final.sdc "$R"/6_final.spef "$R"/6_final.v
  make DESIGN_CONFIG="$CFG" FLOW_VARIANT=v2final NUM_CORES=2 OPENROAD_EXE="$OPENROAD_EXE" YOSYS_EXE="$YOSYS_EXE" GDS_FINAL_FILE= finish > "$WORK/top-v2final-finish.log" 2>&1
  echo $? > "$WORK/top-v2final-finish.exit"
else
  echo "usage: $0 {route|finish}" >&2; exit 2
fi
echo "TOP_V2FINAL_${STAGE}_DONE"
