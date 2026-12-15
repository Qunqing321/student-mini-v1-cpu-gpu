#!/usr/bin/env bash
W=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d
echo "== source"
ls -l "$W/source" | head -20
echo "== derivation"
head -80 "$W/source-derivation.json"
echo "== rtl files"
find "$W/source" -maxdepth 3 -name 'physical*' -o -name '*adapter*' -o -name '*bridge*' | head -20
echo "== Makefile"
head -40 "$W/Makefile"
