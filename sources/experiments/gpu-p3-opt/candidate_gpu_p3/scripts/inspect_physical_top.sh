#!/usr/bin/env bash
W=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d
echo "== physical-top.sv"
sed -n '1,200p' "$W/source/sim/rtlsim/physical-top.sv"
echo "== physical-project.v module ports"
grep -n 'module mini_physical_Vortex\|clk\|reset\|axi' "$W/source/sim/rtlsim/physical-project.v" | head -40
