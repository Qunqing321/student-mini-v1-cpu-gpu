#!/usr/bin/env bash
B=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-protocol-rtl
W=$(ls -dt "$B"/*/ | head -1)
echo "work=$W"
cat "$W/heartbeat.json" 2>/dev/null; echo
ls -lt "$W" | head -8
for f in configure kernel compile library build.json; do
  echo "--- $f.log"
  tail -6 "$W/$f.log" 2>/dev/null
done
