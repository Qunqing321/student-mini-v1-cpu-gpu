#!/usr/bin/env bash
set -euo pipefail
# Usage: build_gpu_variant.sh <variant-build-dir> [extra hipcc CXXFLAGS via EXTRA_CXXFLAGS]
V="$1"
R=/mnt/d/student-mini-v1-gpu-resign
B=$R/inputs/sources/build/student-mini/gpu-platform-rtl/bab05b8d5d89bc7f2799d4a9a6d29a3c4fc0c233e86a7fbab13aa0faa6cfc21f
T=/mnt/d/open-soc-ai-labs-vortex-tools
export PATH=/home/qunqing/cc-bin:/home/qunqing/hosttools/bin:$T/verilator/bin:$T/riscv32-gnu-toolchain/bin:/usr/bin:/bin
export LD_LIBRARY_PATH=/usr/lib/x86_64-linux-gnu:$T/chipstar/lib:$T/pocl/lib:$B/vortex-build/sw/runtime:$T/llvm-vortex/lib:/home/qunqing/hosttools/root/usr/lib/x86_64-linux-gnu:/home/qunqing/hosttools/root/usr/lib:/usr/lib:/lib/x86_64-linux-gnu:/lib
export HIP_CLANG_PATH=$T/llvm-vortex-host/bin
export CUDA_VISIBLE_DEVICES=
export HIP_VISIBLE_DEVICES=
export CHIP_BE=opencl
export THREADS=2
export MAKEFLAGS=-j2
cd "$V"
exec /home/qunqing/hosttools/bin/make all PERF=1 THREADS=2
