#!/usr/bin/env bash
set -u
W=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d
grep -rn "L3_MEM_PORTS" "$W/source/sim/rtlsim" "$W/vortex-build/hw" 2>/dev/null | head -20
echo ===
grep -n "mem_req_ready\|mem_rsp_valid\|mem_rsp_data" "$W/source/sim/rtlsim/processor.cpp" | head -30
echo ===
grep -n "mem_bus_eval\|mem_bus_reset\|eval()" "$W/source/sim/rtlsim/processor.cpp" | head -30
