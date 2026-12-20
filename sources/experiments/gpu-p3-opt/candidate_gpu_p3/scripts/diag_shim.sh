#!/usr/bin/env bash
set -u
W=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d
grep -rn 'mem_req_addr' "$W/source/sim/rtlsim" "$W/source/sim/common" 2>/dev/null | grep -v processor.cpp | head -40
echo ===
find "$W/source" -name '*.v' -o -name '*.sv' | xargs grep -ln 'rtlsim_shim' 2>/dev/null | head
