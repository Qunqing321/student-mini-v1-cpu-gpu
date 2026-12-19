#!/usr/bin/env bash
W=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d
echo "== sram wrapper files"
find "$W" -name '*sram*' -o -name '*banked*' | head -20
echo "== project-banked macro mapping sample"
grep -n 'vortex_sp_\|vortex_dp_\|CSB\|WEB\|clk' "$W/source/sim/rtlsim/physical-project.v" | head -60
echo "== wrappers"
for f in $(find "$W" -name 'vortex_banked_large_sram_wrappers.sv'); do echo "-- $f"; grep -n 'CSB\|WEB\|module\|assign' "$f" | head -60; done
