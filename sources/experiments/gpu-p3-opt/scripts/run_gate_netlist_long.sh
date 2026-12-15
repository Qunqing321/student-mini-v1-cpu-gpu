#!/usr/bin/env bash
# Run the real gate netlist model in place of the generated proxy model.
set -u
R=/mnt/d/student-mini-v1-gpu-resign
W=$R/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d
NET=$R/work/gate-netlist/librtlsim.so
RT=$W/vortex-build/sw/runtime
if [ ! -f "$NET" ]; then
  echo "missing $NET" >&2
  exit 1
fi
if [ ! -f "$R/work/gate-netlist/librtlsim-proxy.so" ]; then
  cp "$RT/librtlsim.so" "$R/work/gate-netlist/librtlsim-proxy.so"
  echo "saved proxy librtlsim.so"
fi
cp "$NET" "$RT/librtlsim.so"
touch "$RT/librtlsim.so"
exec bash "$R/scripts/run_gate_direct_long.sh" "$@"
