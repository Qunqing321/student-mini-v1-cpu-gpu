#!/usr/bin/env bash
set -u
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
V=student-mini-gpu-block-timing-q0
RES=$R/work/orfs/results/sky130hd/vortex_physical_top_q0/$V
export STUDENT_MINI_ANT_ODB="$RES/6_final.odb"
export STUDENT_MINI_ANT_V="$RES/6_final.ant.v"
/home/qunqing/openroad-deb/usr/bin/openroad -exit -no_splash -threads 2 \
  "$R/integration/student-mini/write_ant_verilog.tcl"
make -C /home/qunqing/orfs-aabf2a/flow DESIGN_CONFIG="$R/work/runs/q0-timing/config.mk" \
  FLOW_VARIANT="$V" NUM_CORES=4 WORK_HOME="$R/work/orfs" \
  OPENROAD_EXE="$R/scripts/openroad" YOSYS_EXE=/home/qunqing/oss-cad-suite/bin/yosys \
  COURSE_ROOT="$R" do-generate_abstract > "$R/work/runs/q0-timing/abstract.log" 2>&1 || true
ls -lh "$RES/6_final.ant.v" "$RES/vortex_physical_top_q0.lef" "$RES/vortex_physical_top_q0_typ.lib" 2>/dev/null
tail -5 "$R/work/runs/q0-timing/abstract.log"
