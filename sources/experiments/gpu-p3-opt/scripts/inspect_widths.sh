#!/usr/bin/env bash
W=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d
echo "== mini_physical_Vortex ports"
sed -n '1,45p' "$W/source/sim/rtlsim/physical-project.v"
echo "== core mem addr width in netlist"
grep -n 'mem_req_addr' "$W/source/sim/rtlsim/physical-project.v" | head -10
echo "== physical top params"
grep -n 'MEM_ADDR_WIDTH\|MEM_DATA_WIDTH\|MEM_PORTS' "$W/source/sim/rtlsim/physical-top.sv" | head
