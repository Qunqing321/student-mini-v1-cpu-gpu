#!/usr/bin/env bash
set -u
R=/mnt/d/student-mini-v1-gpu-resign
V=student-mini-gpu-block-final-q0-eco
SRC=$R/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-shift-q0
DST=$R/work/orfs/results/sky130hd/vortex_physical_top_q0/$V
mkdir -p "$DST" "$R/work/orfs/logs/sky130hd/vortex_physical_top_q0/$V" "$R/work/orfs/reports/sky130hd/vortex_physical_top_q0/$V"
cp "$SRC/6_final.skew2.bus.odb" "$DST/6_final.odb"
cp "$SRC/6_final.skew2.bus.v" "$DST/6_final.v"
cp "$SRC/6_final.skew2.bus.spef" "$DST/6_final.spef"
cp "$SRC/6_final.sdc" "$DST/6_final.sdc"
cp "$R/work/runs/q0-shift/config.mk" "$DST/config.mk"
source "$R/scripts/env.sh"
export STUDENT_MINI_ODB="$DST/6_final.odb"
export STUDENT_MINI_DEF="$DST/6_final.def"
/home/qunqing/openroad-deb/usr/bin/openroad -exit -no_splash -threads 2 "$R/scripts/tmp_write_def.tcl"
make -C /home/qunqing/orfs-aabf2a/flow DESIGN_CONFIG="$DST/config.mk" FLOW_VARIANT="$V" \
  NUM_CORES=4 WORK_HOME="$R/work/orfs" OPENROAD_EXE="$R/scripts/openroad" \
  YOSYS_EXE=/home/qunqing/oss-cad-suite/bin/yosys COURSE_ROOT="$R" \
  do-generate_abstract > "$R/work/runs/q0-final-eco-abstract.log" 2>&1 || true
ls -lh "$DST/6_final.odb" "$DST/6_final.def" "$DST/6_final.v" "$DST/6_final.sdc" "$DST/6_final.spef" "$DST/vortex_physical_top_q0.lef" "$DST/vortex_physical_top_q0_typ.lib"
