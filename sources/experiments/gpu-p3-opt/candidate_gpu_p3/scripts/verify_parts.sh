#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
P=$R/third_party/toolchain-parts
while IFS='|' read -r rel want; do
  want=${want%$'\r'}
  [ -z "$rel" ] && continue
  f="$P/$rel"
  if [ ! -f "$f" ]; then echo "MISSING $rel"; continue; fi
  got=$(git hash-object "$f")
  if [ "$got" != "$want" ]; then echo "BAD $rel $got != $want"; else echo "OK $rel"; fi
done < "$R/third_party/download-lists/all-sha.txt"
