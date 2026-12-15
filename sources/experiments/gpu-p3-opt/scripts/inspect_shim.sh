#!/usr/bin/env bash
W=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d
echo "== rtlsim_shim"
sed -n '1,160p' "$W/source/sim/rtlsim/rtlsim_shim.sv"
echo "== bridge"
sed -n '1,200p' "$W/inputs/sources/tests/rtl/student_mini_gpu_physical_bridge.sv" 2>/dev/null
echo "== bridge actual"
sed -n '1,200p' /mnt/d/student-mini-v1-gpu-resign/inputs/sources/tests/rtl/student_mini_gpu_physical_bridge.sv
