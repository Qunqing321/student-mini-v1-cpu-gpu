#!/usr/bin/env bash
set -u
B=/mnt/d/student-mini-v1-cpu-gpu-build
FLOW=/home/qunqing/OpenROAD-flow-scripts/flow
ROOT=/mnt/e/v2_closure
SRC=/mnt/e/sram_uarthack/banks-uarthack-registered
VARIANT=v2final
mkdir -p "$ROOT/bank_logs"
run_bank() {
  i=$1
  name=student_mini_cpu_rom_bank_$i
  cfgdir=$ROOT/orfs/$name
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
export PDN_TCL = /mnt/d/student-mini-v1-cpu-gpu/sources/integration/student-mini/rom_bank_pdn.tcl
export MAX_ROUTING_LAYER = met4
EOF
  cp "$B/orfs/candidate-$name/constraint.sdc" "$cfgdir/constraint.sdc"
  cp "$B/orfs/candidate-$name/io.tcl" "$cfgdir/io.tcl"
  (
    export PATH=/home/qunqing/openroad-deb/usr/bin:/home/qunqing/oss-cad-suite/bin:/home/qunqing/venv312/bin:/home/qunqing/hosttools/root/usr/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
    export YOSYS_EXE=/home/qunqing/oss-cad-suite/bin/yosys
    export OPENROAD_EXE=/home/qunqing/openroad-deb/usr/bin/openroad
    export TCL_LIBRARY=/home/qunqing/or-deps/usr/share/tcltk/tcl8.6
    export LD_LIBRARY_PATH=/home/qunqing/openroad-deb/opt/or-tools/lib:/home/qunqing/or-deps/usr/lib/x86_64-linux-gnu:/home/qunqing/or-deps/usr/lib:/home/qunqing/hosttools/root/usr/lib/x86_64-linux-gnu:/home/qunqing/hosttools/root/lib/x86_64-linux-gnu
    cd "$FLOW"
    make DESIGN_CONFIG="$cfgdir/config.mk" FLOW_VARIANT=$VARIANT NUM_CORES=2 OPENROAD_EXE="$OPENROAD_EXE" YOSYS_EXE="$YOSYS_EXE" > "$ROOT/bank_logs/$name.log" 2>&1
    rc=$?
    if [ "$rc" -eq 0 ]; then
      make DESIGN_CONFIG="$cfgdir/config.mk" FLOW_VARIANT=$VARIANT NUM_CORES=2 OPENROAD_EXE="$OPENROAD_EXE" YOSYS_EXE="$YOSYS_EXE" generate_abstract >> "$ROOT/bank_logs/$name.log" 2>&1
      rc=$?
    fi
    echo $rc > "$ROOT/bank_logs/$name.exit"
  )
}
export -f run_bank
export B FLOW ROOT SRC VARIANT
for i in 00 01 02 03 04 05 06 07; do run_bank $i & done; wait
for i in 08 09 10 11 12 13 14 15; do run_bank $i & done; wait
for i in 16 17 18 19 20 21 22 23; do run_bank $i & done; wait
run_bank 24
echo BANK_FLOW_FINAL_DONE
