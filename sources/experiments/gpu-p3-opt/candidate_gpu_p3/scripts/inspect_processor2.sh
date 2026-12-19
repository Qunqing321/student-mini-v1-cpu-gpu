#!/usr/bin/env bash
W=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d
P="$W/source/sim/rtlsim/processor.cpp"
echo "== top of processor"
sed -n '1,180p' "$P"
echo "== reset/pump"
sed -n '240,330p' "$P"
