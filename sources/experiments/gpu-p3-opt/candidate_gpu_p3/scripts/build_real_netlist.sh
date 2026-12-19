#!/usr/bin/env bash
set -u
R=/mnt/d/student-mini-v1-gpu-resign
W=$R/work/gate-netlist
export PATH=/home/qunqing/cc-bin:/home/qunqing/hosttools/bin:$R/third_party/vortex-tools/verilator/bin:/usr/bin:/bin:/usr/local/bin
export LD_LIBRARY_PATH=/home/qunqing/hosttools/root/usr/lib/x86_64-linux-gnu:/home/qunqing/hosttools/root/usr/lib:/mnt/d/open-soc-ai-labs-vortex-tools/llvm-vortex/lib:/mnt/d/open-soc-ai-labs-vortex-tools/pocl/lib:/mnt/d/open-soc-ai-labs-vortex-tools/chipstar/lib
cd "$W"
rm -rf obj_dir
{
  echo "START $(date '+%F %T')"
  eval "$(cat build_cmd.txt)"
  echo "BUILD_RC=$? $(date '+%F %T')"
} > build2.log 2>&1
tail -3 build2.log
