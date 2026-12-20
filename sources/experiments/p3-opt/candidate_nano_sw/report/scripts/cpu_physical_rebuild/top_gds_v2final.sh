#!/usr/bin/env bash
# Merge v2final top DEF with sky130 std-cell, SRAM macro and 25 bank GDS files.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORK="${CPU_PHYS_WORK:-${WORK:-$HERE/../cpu_physical_rebuild_work}}"
FLOW="${ORFS_FLOW:-/home/qunqing/OpenROAD-flow-scripts/flow}"
CIEL_PDK="${CIEL_PDK:-/home/qunqing/.ciel/ciel/sky130/versions/120b0bd69c745825a0b8b76f364043a1cd08bb6a/sky130A}"
ORAM_MACRO_DIR="${ORAM_MACRO_DIR:-/home/qunqing/oram-work/macro/vortex_sp_32x1024_w4}"
INPUTS="${INPUTS:-$HERE/inputs}"
G="$WORK/gds"
STD="$CIEL_PDK/libs.ref/sky130_fd_sc_hd/gds/sky130_fd_sc_hd.gds"
SRAM="$ORAM_MACRO_DIR/vortex_sp_32x1024_w4.gds"
TECH="${KLAYOUT_TECH:-$INPUTS/klayout_top.lyt}"
DEF="$FLOW/results/sky130hd/cpu_student_mini_physical_top_asic/v2final/6_final.def"
OUT="$G/top/cpu_student_mini_physical_top_asic.gds"
LOG="$G/logs/top.log"
mkdir -p "$G/top" "$G/logs"
IN="$STD $SRAM"
for n in $(seq -w 0 24); do
  IN="$IN $FLOW/results/sky130hd/student_mini_cpu_rom_bank_$n/v2final/6_1_merged.gds"
done
cd "$G"
klayout -zz -rd design_name=cpu_student_mini_physical_top_asic \
  -rd in_def="$DEF" \
  -rd in_files="$IN" \
  -rd tech_file="$TECH" \
  -rd layer_map= \
  -rd seal_file= \
  -rd out_file="$OUT" \
  -r "$FLOW/util/def2stream.py" > "$LOG" 2>&1
echo "$OUT"
