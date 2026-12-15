#!/usr/bin/env bash
W=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d
echo "== build Makefile"
sed -n '1,80p' "$W/Makefile"
echo "== source rtlsim Makefile"
sed -n '1,120p' "$W/source/sim/rtlsim/Makefile"
echo "== rtlsim build dirs"
ls -d "$W/vortex-build/sw/runtime/rtlsim" "$W/source/sim/rtlsim/obj_dir" 2>/dev/null
