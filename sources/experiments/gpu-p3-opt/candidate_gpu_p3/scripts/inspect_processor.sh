#!/usr/bin/env bash
W=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d
P="$W/source/sim/rtlsim/processor.cpp"
echo "== file"
ls -l "$P"
echo "== clock/reset/mem"
grep -n 'clk\|reset\|mem_base\|80000000\|main_mem\|read_mem\|write_mem\|MEM\|mem_req' "$P" | head -100
echo "== phys bridge"
grep -n 'clk\|reset\|mem_req\|mem_rsp\|host_cmd' "$W/../ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/rtlsim_shim.sv" 2>/dev/null | head
