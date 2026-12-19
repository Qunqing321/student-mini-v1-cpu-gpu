#!/usr/bin/env bash
set -euo pipefail
export PATH=/home/qunqing/cc-bin:/home/qunqing/hosttools/bin:/mnt/d/open-soc-ai-labs-vortex-tools/verilator/bin:/mnt/d/open-soc-ai-labs-vortex-tools/riscv32-gnu-toolchain/bin:/usr/bin:/bin
export LD_LIBRARY_PATH=/home/qunqing/hosttools/root/usr/lib/x86_64-linux-gnu:/home/qunqing/hosttools/root/usr/lib:/usr/lib/x86_64-linux-gnu:/usr/lib:/lib/x86_64-linux-gnu:/lib:/mnt/d/open-soc-ai-labs-vortex-tools/chipstar/lib:/mnt/d/open-soc-ai-labs-vortex-tools/pocl/lib:/mnt/d/open-soc-ai-labs-vortex-tools/llvm-vortex/lib
export HIP_CLANG_PATH=/mnt/d/open-soc-ai-labs-vortex-tools/llvm-vortex-host/bin
ROOT=/mnt/d/student-mini-v1-gpu-resign/work/optimization/variant_activity
for v in scale_only q22_only route_only runtime_inline; do
  (
    cd "$ROOT/$v"
    make -j2 > compile.log 2>&1 && echo "BUILD_OK $v"
  ) &
done
wait
for v in scale_only q22_only route_only runtime_inline; do
  ls -l "$ROOT/$v/student_mini"
done
