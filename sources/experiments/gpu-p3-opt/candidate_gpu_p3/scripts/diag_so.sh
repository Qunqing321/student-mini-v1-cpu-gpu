#!/usr/bin/env bash
set -u
W=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d
ls -l --time-style=full-iso "$W/vortex-build/sw/runtime/librtlsim.so"
ls -ld --time-style=full-iso "$W/vortex-build/sw/runtime/librtlsim.so.obj_dir" 2>/dev/null || echo NO_OBJ_DIR
find "$W/vortex-build" -name '*.so' -newermt '2026-12-13 18:00' -printf '%TY-%Tm-%Td %TH:%TM %p\n' 2>/dev/null | sort | tail -20
echo ===
grep -n 'physical-project\|VERILATOR\|libverilator' "$W/vortex-build/sim/rtlsim/Makefile" 2>/dev/null | head -30
echo ===
sed -n '1,50p' "$W/vortex-build/sim/rtlsim/Makefile" 2>/dev/null
