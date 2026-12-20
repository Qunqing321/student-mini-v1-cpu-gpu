#!/usr/bin/env bash
set -euo pipefail
V="$1"
T=/mnt/d/open-soc-ai-labs-vortex-tools
export PATH=/home/qunqing/cc-bin:/home/qunqing/hosttools/bin:$T/verilator/bin:$T/riscv32-gnu-toolchain/bin:/usr/bin:/bin
export LD_LIBRARY_PATH=/usr/lib/x86_64-linux-gnu:$T/chipstar/lib:$T/pocl/lib:$T/llvm-vortex/lib:/home/qunqing/hosttools/root/usr/lib/x86_64-linux-gnu:/home/qunqing/hosttools/root/usr/lib:/usr/lib:/lib/x86_64-linux-gnu:/lib
export HIP_CLANG_PATH=$T/llvm-vortex-host/bin
export CUDA_VISIBLE_DEVICES=
export HIP_VISIBLE_DEVICES=
export CHIP_BE=opencl
export THREADS=2
export MAKEFLAGS=-j2
cd "$V"
rm -f native_nano device_compat.o kernel_compat/libvortex2.a
exec /home/qunqing/hosttools/bin/make all THREADS=2
