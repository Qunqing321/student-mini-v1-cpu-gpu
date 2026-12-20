#!/usr/bin/env bash
W=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d
P="$W/source/sim/rtlsim/physical-project.v"
echo "== VX_sp_ram_asic occurrences"
grep -n 'module VX_sp_ram_asic\|module VX_dp_ram_asic\|g_vortex_sp_\|g_vortex_dp_' "$P" | head -20
echo "== wrapper section"
N=$(grep -n 'module VX_sp_ram_asic' "$P" | head -1 | cut -d: -f1)
if [ -n "$N" ]; then sed -n "$((N)),$((N+120))p" "$P"; fi
