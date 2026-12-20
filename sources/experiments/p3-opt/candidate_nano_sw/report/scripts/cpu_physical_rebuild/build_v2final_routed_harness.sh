#!/usr/bin/env bash
# Rebuild the v2final routed gate harness (Verilator) from ORFS v2final netlists.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="${REPO_ROOT:-$(cd "$HERE/../../../../../../.." && pwd)}"
FLOW="${ORFS_FLOW:-/home/qunqing/OpenROAD-flow-scripts/flow}"
OUT="${V2FINAL_HARNESS_DIR:-$HERE/harness}"
VERILATOR="${VERILATOR:-/home/qunqing/oss-cad-suite/bin/verilator}"
mkdir -p "$OUT"
export PATH="$(dirname "$VERILATOR"):/home/qunqing/cc-bin:/home/qunqing/hosttools/root/usr/bin:/usr/local/bin:/usr/bin:/bin"
export LD_LIBRARY_PATH="/home/qunqing/or-deps/usr/lib/x86_64-linux-gnu:/home/qunqing/openroad-deb/opt/or-tools/lib:/home/qunqing/or-deps/usr/lib:/home/qunqing/hosttools/root/usr/lib/x86_64-linux-gnu:/home/qunqing/hosttools/root/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}"
FILES=(
  "$HERE/harness/sky130_clean_lib_v2final.v"
  "$HERE/harness/sram_sync_model.v"
  "$HERE/original_v2_closure/wrapper.sv"
  "$FLOW/results/sky130hd/cpu_student_mini_physical_top_asic/v2final/6_final.v"
)
for i in $(seq -w 0 24); do
  FILES+=("$FLOW/results/sky130hd/student_mini_cpu_rom_bank_${i}/v2final/6_final.v")
done
rm -rf "$OUT/obj"
cd "$OUT"
# driver needs sdram_model.h from build tree; pass include path via SDRAM_INCLUDE
INC="${SDRAM_INCLUDE:-/mnt/d/student-mini-v1-cpu-gpu-build}"
verilator --cc --exe --build --top-module cpu_boundary_replay -Wno-fatal -j 4 \
  --Mdir obj -CFLAGS "-O3 -march=native -I$INC" "${FILES[@]}" \
  "$HERE/original_v2_closure/minimal_driver.cpp" > build.log 2>&1
echo $? > build.exit
tail -5 build.log
