#!/usr/bin/env bash
W=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d
export PATH=/home/qunqing/cc-bin:/home/qunqing/hosttools/bin:/mnt/d/student-mini-v1-gpu-resign/third_party/vortex-tools/verilator/bin:/usr/bin:/bin:/usr/local/bin
export LD_LIBRARY_PATH=/home/qunqing/hosttools/root/usr/lib/x86_64-linux-gnu:/home/qunqing/hosttools/root/usr/lib:/mnt/d/open-soc-ai-labs-vortex-tools/llvm-vortex/lib:/mnt/d/open-soc-ai-labs-vortex-tools/pocl/lib:/mnt/d/open-soc-ai-labs-vortex-tools/chipstar/lib
cd "$W"
make -j2 -C vortex-build/sw/runtime/rtlsim DESTDIR="$W/vortex-build/sw/runtime" > /mnt/d/student-mini-v1-gpu-resign/work/gate-dram-write-rebuild.log 2>&1
echo rc=$?
tail -3 /mnt/d/student-mini-v1-gpu-resign/work/gate-dram-write-rebuild.log
