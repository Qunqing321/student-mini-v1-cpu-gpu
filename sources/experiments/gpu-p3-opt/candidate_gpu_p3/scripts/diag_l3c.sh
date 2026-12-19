#!/usr/bin/env bash
set -u
F=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v
grep -n 'mem_bus_if\[[01]\]\.' "$F" | head -60
echo ===
grep -n 'g_mem_bus_if\[[01]\]' "$F" | head -40
