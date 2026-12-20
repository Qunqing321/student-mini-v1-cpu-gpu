#!/bin/bash
set -u
export PATH=/home/qunqing/openroad-deb/usr/bin:/home/qunqing/oss-cad-suite/bin:/home/qunqing/hosttools/root/usr/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
export YOSYS_EXE=/home/qunqing/oss-cad-suite/bin/yosys
export OPENROAD_EXE=/home/qunqing/openroad-deb/usr/bin/openroad
export TCL_LIBRARY=/home/qunqing/or-deps/usr/share/tcltk/tcl8.6
export LD_LIBRARY_PATH=/home/qunqing/openroad-deb/opt/or-tools/lib:/home/qunqing/or-deps/usr/lib/x86_64-linux-gnu:/home/qunqing/or-deps/usr/lib:${LD_LIBRARY_PATH:-}
cd /home/qunqing/OpenROAD-flow-scripts/flow
R=results/sky130hd/cpu_student_mini_physical_top_asic/v2final
rm -f "$R"/5_3_fillcell.odb "$R"/6_1_fill.odb "$R"/6_final.def "$R"/6_final.odb "$R"/6_final.sdc "$R"/6_final.spef "$R"/6_final.v
make DESIGN_CONFIG=/mnt/e/v2_closure/top-nanosw-v2final/config.mk FLOW_VARIANT=v2final GDS_FINAL_FILE= finish > /mnt/e/v2_closure/top-v2final-finish.log 2>&1
echo $? > /mnt/e/v2_closure/top-v2final-finish.exit
echo TOP_NANOSW_FINISH_DONE
