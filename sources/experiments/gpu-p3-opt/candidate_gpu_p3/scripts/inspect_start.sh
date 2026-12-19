#!/usr/bin/env bash
W=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d
P="$W/source/sim/rtlsim/processor.cpp"
grep -n 'start\|dcr_req\|dcr_rsp\|busy' "$P" | head -80
echo "== physical-top command adapter"
sed -n '1,200p' /mnt/d/student-mini-v1-gpu-resign/inputs/sources/shared/rtl/vortex_command_adapter.sv 2>/dev/null || find /mnt/d/student-mini-v1-gpu-resign -name vortex_command_adapter.sv | head
