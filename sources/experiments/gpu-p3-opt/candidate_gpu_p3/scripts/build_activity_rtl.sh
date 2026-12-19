#!/usr/bin/env bash
set -euo pipefail
R=/mnt/d/student-mini-v1-gpu-resign
export LD_LIBRARY_PATH="/home/qunqing/hosttools/root/usr/lib/x86_64-linux-gnu:/home/qunqing/hosttools/root/usr/lib:/usr/lib/x86_64-linux-gnu:/usr/lib:/lib/x86_64-linux-gnu:/lib:/mnt/d/open-soc-ai-labs-vortex-tools/chipstar/lib:/mnt/d/open-soc-ai-labs-vortex-tools/pocl/lib:/mnt/d/open-soc-ai-labs-vortex-tools/llvm-vortex/lib"
export PATH="/home/qunqing/cc-bin:/home/qunqing/hosttools/bin:/mnt/d/open-soc-ai-labs-vortex-tools/verilator/bin:/mnt/d/open-soc-ai-labs-vortex-tools/riscv32-gnu-toolchain/bin:/usr/bin:/bin"
exec python3 "$R/inputs/sources/scripts/run_student_mini_gpu_activity_trace.py" build \
  --boundary "$R/inputs/sources/build/student-mini/gpu-macro-boundary/44d8dbca3cea9d0a3d05b3fbfaf75e94a8ce94d40f466d75eb5f850d909b3a47" \
  --functional "$1"
