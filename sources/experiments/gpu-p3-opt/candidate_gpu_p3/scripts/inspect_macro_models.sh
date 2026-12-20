#!/usr/bin/env bash
W=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d
echo "== Makefile macro refs"
grep -n '32x256\|models\|macro' "$W/Makefile" | head -30
echo "== build model files"
find "$W" -name '*32x256*' | head -20
echo "== macro boundary models"
find /mnt/d/student-mini-v1-gpu-resign/work/macros -name 'vortex_sp_32x256_w1.v' | head
find /mnt/d/student-mini-v1-gpu-resign/work/macros -name '*.v' | head -20
