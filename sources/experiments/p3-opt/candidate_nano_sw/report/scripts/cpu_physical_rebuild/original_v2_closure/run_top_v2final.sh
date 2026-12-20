#!/usr/bin/env bash
set -u
export PATH=/home/qunqing/openroad-deb/usr/bin:/home/qunqing/oss-cad-suite/bin:/home/qunqing/venv312/bin:/home/qunqing/hosttools/root/usr/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
export YOSYS_EXE=/home/qunqing/oss-cad-suite/bin/yosys
export OPENROAD_EXE=/home/qunqing/openroad-deb/usr/bin/openroad
export TCL_LIBRARY=/home/qunqing/or-deps/usr/share/tcltk/tcl8.6
export LD_LIBRARY_PATH=/home/qunqing/openroad-deb/opt/or-tools/lib:/home/qunqing/or-deps/usr/lib/x86_64-linux-gnu:/home/qunqing/or-deps/usr/lib:/home/qunqing/hosttools/root/usr/lib/x86_64-linux-gnu:/home/qunqing/hosttools/root/lib/x86_64-linux-gnu
cd /home/qunqing/OpenROAD-flow-scripts/flow
make DESIGN_CONFIG=/mnt/e/v2_closure/top-nanosw-v2final/config.mk FLOW_VARIANT=v2final NUM_CORES=2 OPENROAD_EXE="$OPENROAD_EXE" YOSYS_EXE="$YOSYS_EXE" > /mnt/e/v2_closure/top-v2final.log 2>&1
echo $? > /mnt/e/v2_closure/top-v2final.exit
echo TOP_V2FINAL_DONE
