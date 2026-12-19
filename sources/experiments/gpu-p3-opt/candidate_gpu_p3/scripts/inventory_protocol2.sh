#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign/inputs/sources
echo "== build/student-mini dirs"
find "$R/build/student-mini" -maxdepth 2 -type d 2>/dev/null | sed 's|.*/build/student-mini/||' | sort -u | head -50
echo "== vectors"
ls -lh /mnt/d/student-mini-v1-cpu-gpu/data/golden/vectors.jsonl
echo "== protocol build dirs"
find "$R" /mnt/d/student-mini-v1-cpu-gpu -type d -name '*protocol*' 2>/dev/null | head -20
echo "== platform rtl build dirs"
find "$R" /mnt/d/student-mini-v1-cpu-gpu -type d -name 'gpu-platform-rtl' 2>/dev/null | head -20
echo "== nano data"
find /mnt/d/student-mini-v1-cpu-gpu/data -maxdepth 3 -iname '*nano*' | head -20
