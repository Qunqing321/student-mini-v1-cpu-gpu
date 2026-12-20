#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign/inputs/sources
echo "== protocol harness files"
ls -l "$R/tests/rtl/student_mini_gpu_protocol_bridge.sv" "$R/scripts/student_mini_gpu_protocol_sources.py" "$R/scripts/assemble_student_mini_gpu_protocol.py" 2>/dev/null
echo "== resources"
ls -l "$R/data/resources/" 2>/dev/null | grep -i -E 'gpu|protocol|nano' | head -30
echo "== data dirs"
find "$R" -maxdepth 2 -type d -name data -o -name resources | head -10
echo "== protocol build"
find "$R/build/student-mini" -maxdepth 2 -type d -name '*protocol*' 2>/dev/null
echo "== nano files"
find "$R" -maxdepth 3 -iname '*nano*' | head -30
