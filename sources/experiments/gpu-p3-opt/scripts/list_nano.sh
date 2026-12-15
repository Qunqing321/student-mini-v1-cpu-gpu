#!/usr/bin/env bash
C=/mnt/d/student-mini-v1-cpu-gpu/sources/build/student-mini/native-nano
echo "== native-nano root"
ls "$C"
echo "== each subdir"
for d in "$C"/*/; do
  echo "-- $d"
  ls "$d" | head -25
done
echo "== inputs.json anywhere under native-nano"
find "$C" -maxdepth 3 -name inputs.json | head
