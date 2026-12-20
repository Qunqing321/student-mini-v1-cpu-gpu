#!/usr/bin/env bash
W=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d
echo "== work"
ls -la "$W" | head -30
echo "== logs"
ls -lh "$W"/*.log 2>/dev/null
echo "== latest log tail"
for f in "$W"/*.log; do echo "--- $f"; tail -8 "$f"; done 2>/dev/null | tail -60
echo "== build bins"
find "$W" -maxdepth 3 -type f \( -name 'Vortex' -o -name '*.so' -o -name '*.a' \) | head -20
echo "== heartbeat"
cat "$W/heartbeat.json" 2>/dev/null
