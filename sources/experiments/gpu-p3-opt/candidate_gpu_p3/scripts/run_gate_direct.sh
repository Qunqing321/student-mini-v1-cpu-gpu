#!/usr/bin/env bash
set -u
R=/mnt/d/student-mini-v1-gpu-resign
W=$R/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d
T=$R/third_party/vortex-tools
export PATH=/home/qunqing/cc-bin:/home/qunqing/hosttools/bin:$T/verilator/bin:/usr/bin:/bin
export LD_LIBRARY_PATH=/home/qunqing/hosttools/root/usr/lib/x86_64-linux-gnu:/home/qunqing/hosttools/root/usr/lib:/mnt/d/open-soc-ai-labs-vortex-tools/llvm-vortex/lib:/mnt/d/open-soc-ai-labs-vortex-tools/pocl/lib:/mnt/d/open-soc-ai-labs-vortex-tools/chipstar/lib
cd "$W"
CMD=$(/home/qunqing/hosttools/bin/make -n run-rtlsim PERF=1 THREADS=2 OPTS="/mnt/d/student-mini-v1-cpu-gpu-build/inputs/inputs.bin $1 1" | tail -1)
timeout 7200 bash -c "$CMD"
