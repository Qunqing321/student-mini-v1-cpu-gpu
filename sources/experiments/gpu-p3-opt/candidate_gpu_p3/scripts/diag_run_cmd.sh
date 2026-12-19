#!/usr/bin/env bash
set -u
W=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d
export PATH=/home/qunqing/cc-bin:/home/qunqing/hosttools/bin:/mnt/d/student-mini-v1-gpu-resign/third_party/vortex-tools/verilator/bin:/usr/bin:/bin
cd "$W"
/home/qunqing/hosttools/bin/make -n run-rtlsim PERF=1 THREADS=2 OPTS="/mnt/d/student-mini-v1-cpu-gpu-build/inputs/inputs.bin 0 1" | tail -3
echo ===
ls -l --time-style=full-iso "$W/vortex-build/sw/runtime/librtlsim.so" 2>/dev/null
ls -l --time-style=full-iso "$W/vortex-build/sim/rtlsim/librtlsim.so" 2>/dev/null
echo ===
grep -n "librtlsim.so" "$W/vortex-build/sim/rtlsim/Makefile" | head -20
