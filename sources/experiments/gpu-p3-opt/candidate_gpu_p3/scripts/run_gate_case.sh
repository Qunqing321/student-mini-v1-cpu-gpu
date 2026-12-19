#!/usr/bin/env bash
set -u
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
W=$R/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d
T=$R/third_party/vortex-tools
export PATH=$T/verilator/bin:/home/qunqing/cc-bin:/home/qunqing/hosttools/bin:/home/qunqing/oss-cad-suite/bin:/usr/local/bin:/usr/bin:/bin
export LD_LIBRARY_PATH=/home/qunqing/hosttools/root/usr/lib/x86_64-linux-gnu:/home/qunqing/hosttools/root/usr/lib:/home/qunqing/xpack-riscv/libexec:$R/third_party/vortex-src/third_party/ramulator:$T/llvm-vortex/lib:$T/pocl/lib:$T/chipstar/lib
export HIP_CLANG_PATH=$T/llvm-vortex-host/bin
export OCL_ICD_LIB_DIR=/home/qunqing/hosttools/root/usr/lib/x86_64-linux-gnu
export CUDA_VISIBLE_DEVICES='' HIP_VISIBLE_DEVICES='' CHIP_BE=opencl VORTEX_PROFILING=0
ulimit -v 8000000
cd "$W"
make -j2 run-rtlsim PERF=1 THREADS=2 OPTS="/mnt/d/student-mini-v1-cpu-gpu-build/inputs/inputs.bin $1 1"
