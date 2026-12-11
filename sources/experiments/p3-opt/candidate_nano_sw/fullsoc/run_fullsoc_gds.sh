#!/bin/bash
set -u
export PATH=/home/qunqing/openroad-deb/usr/bin:/home/qunqing/oss-cad-suite/bin:/home/qunqing/hosttools/root/usr/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
export YOSYS_EXE=/home/qunqing/oss-cad-suite/bin/yosys
export OPENROAD_EXE=/home/qunqing/openroad-deb/usr/bin/openroad
export KLAYOUT_CMD=/usr/bin/klayout
export TCL_LIBRARY=/home/qunqing/or-deps/usr/share/tcltk/tcl8.6
export LD_LIBRARY_PATH=/home/qunqing/or-deps/usr/lib/x86_64-linux-gnu:/home/qunqing/openroad-deb/opt/or-tools/lib:/home/qunqing/or-deps/usr/lib:/home/qunqing/hosttools/root/usr/lib/x86_64-linux-gnu:/home/qunqing/hosttools/root/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}
cd /home/qunqing/OpenROAD-flow-scripts/flow
R=results/sky130hd/cpu_student_mini_physical_top_asic/fullsoc
ARGS=""
for f in 1_synth.odb 2_1_floorplan.odb 2_2_floorplan_macro.odb 2_3_floorplan_tapcell.odb 2_4_floorplan_pdn.odb 2_floorplan.odb \
         3_1_place_gp_skip_io.odb 3_2_place_iop.odb 3_3_place_gp.odb 3_4_place_resized.odb 3_5_place_dp.odb 3_place.odb \
         4_1_cts.odb 4_cts.odb 5_1_grt.odb 5_2_route.odb 5_3_fillcell.odb 5_route.odb \
         6_1_fill.odb 6_final.def 6_final.v 6_final.sdc; do
  ARGS="$ARGS -o $R/$f"
done
make DESIGN_CONFIG=/mnt/d/student-mini-v1-cpu-gpu-build/top-fullsoc/config_gds.mk FLOW_VARIANT=fullsoc NUM_CORES=2 $ARGS gds \
  > /mnt/d/student-mini-v1-cpu-gpu-build/fullsoc-gds.log 2>&1
echo $? > /mnt/d/student-mini-v1-cpu-gpu-build/fullsoc-gds.exit
echo FULLSOC_GDS_DONE
