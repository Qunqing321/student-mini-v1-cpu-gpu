#!/usr/bin/env bash
# Isolated tool environment for the GPU re-signoff work.
# All outputs go under the new work directory; nothing writes to the source repo.
export WORK_ROOT=/mnt/d/student-mini-v1-gpu-resign
export INPUTS="$WORK_ROOT/inputs"
export WORK="$WORK_ROOT/work"
export LOGS="$WORK_ROOT/logs"
export ORFS=/home/qunqing/orfs-aabf2a/flow
export OPENRAM=/home/qunqing/openram-locked
export OPENROAD=/home/qunqing/openroad-deb/usr/bin/openroad
export STA=/home/qunqing/openroad-deb/usr/bin/sta
export YOSYS=/home/qunqing/oss-cad-suite/bin/yosys
export LD_LIBRARY_PATH=/home/qunqing/openroad-deb/opt/or-tools/lib:/home/qunqing/openroad-deb/opt/qt/lib:/home/qunqing/or-deps/usr/lib/x86_64-linux-gnu:/home/qunqing/oss-cad-suite/lib:${LD_LIBRARY_PATH:-}
export TCL_LIBRARY=/home/qunqing/or-deps/usr/share/tcltk/tcl8.6
export PATH=/home/qunqing/hosttools/root/usr/bin:/home/qunqing/oss-cad-suite/bin:/usr/local/bin:/usr/bin:/bin

# OpenROAD -python embeds Python 3.12; point it at the bundled stdlib only for python scripts.
if [ "${1:-}" = "-python" ]; then
  export PYTHONHOME=/home/qunqing/or-deps/usr
fi
