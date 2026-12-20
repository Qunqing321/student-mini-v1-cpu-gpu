#!/usr/bin/env bash
# Run the 25 v2final registered ROM bank ORFS flows (finish + generate_abstract).
# Paths are supplied by rebuild_candidate_nano_sw_physical.sh or environment.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INPUTS="${INPUTS:-$HERE/inputs}"
WORK="${CPU_PHYS_WORK:-${WORK:-$HERE/../cpu_physical_rebuild_work}}"
FLOW="${ORFS_FLOW:-/home/qunqing/OpenROAD-flow-scripts/flow}"
OPENROAD="${OPENROAD:-/home/qunqing/openroad-deb/usr/bin/openroad}"
YOSYS="${YOSYS:-/home/qunqing/oss-cad-suite/bin/yosys}"
REPO_ROOT="${REPO_ROOT:-$(cd "$HERE/../../../../../../.." && pwd)}"
SRC="${BANKS_SRC:-$INPUTS/banks}"
VARIANT=v2final
ROOT="$WORK"
mkdir -p "$ROOT/bank_logs" "$ROOT/orfs"
run_bank() {
  local i=$1
  local name="student_mini_cpu_rom_bank_$i"
  local cfgdir="$ROOT/orfs/$name"
  mkdir -p "$cfgdir"
  cat > "$cfgdir/config.mk" <<EOF
export PLATFORM = sky130hd
export DESIGN_NAME = $name
export VERILOG_FILES = $SRC/$name.v
export SDC_FILE = $cfgdir/constraint.sdc
export DIE_AREA = 0 0 300 300
export CORE_AREA = 10 10 290 290
export PLACE_DENSITY = 0.25
export IO_CONSTRAINTS = $cfgdir/io.tcl
export SYNTH_MEMORY_MAX_BITS = 500000
export NUM_CORES = 2
export PDN_TCL = $REPO_ROOT/sources/integration/student-mini/rom_bank_pdn.tcl
export MAX_ROUTING_LAYER = met4
EOF
  cp "$INPUTS/bank_constraint.sdc" "$cfgdir/constraint.sdc"
  cp "$INPUTS/bank_io.tcl" "$cfgdir/io.tcl"
  (
    export PATH="$(dirname "$OPENROAD"):$(dirname "$YOSYS"):/home/qunqing/venv312/bin:/home/qunqing/hosttools/root/usr/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
    export YOSYS_EXE="$YOSYS"
    export OPENROAD_EXE="$OPENROAD"
    cd "$FLOW"
    make DESIGN_CONFIG="$cfgdir/config.mk" FLOW_VARIANT=$VARIANT NUM_CORES=2 OPENROAD_EXE="$OPENROAD_EXE" YOSYS_EXE="$YOSYS_EXE" > "$ROOT/bank_logs/$name.log" 2>&1
    rc=$?
    if [ "$rc" -eq 0 ]; then
      make DESIGN_CONFIG="$cfgdir/config.mk" FLOW_VARIANT=$VARIANT NUM_CORES=2 OPENROAD_EXE="$OPENROAD_EXE" YOSYS_EXE="$YOSYS_EXE" generate_abstract >> "$ROOT/bank_logs/$name.log" 2>&1
      rc=$?
    fi
    echo $rc > "$ROOT/bank_logs/$name.exit"
    return $rc
  )
}
export -f run_bank
export FLOW ROOT SRC VARIANT INPUTS REPO_ROOT OPENROAD YOSYS
for batch in "00 01 02 03 04 05 06 07" "08 09 10 11 12 13 14 15" "16 17 18 19 20 21 22 23"; do
  pids=()
  for i in $batch; do run_bank "$i" & pids+=("$!"); done
  for pid in "${pids[@]}"; do wait "$pid"; done
done
run_bank 24
# fail when any bank exited non-zero
for i in $(seq -w 0 24); do
  rc=$(cat "$ROOT/bank_logs/student_mini_cpu_rom_bank_$i.exit" 2>/dev/null || echo missing)
  [ "$rc" = "0" ] || { echo "bank $i failed rc=$rc" >&2; exit 1; }
done
echo "BANK_FLOW_V2FINAL_DONE"
