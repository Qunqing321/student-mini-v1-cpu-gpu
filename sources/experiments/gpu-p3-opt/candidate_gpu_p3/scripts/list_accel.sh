#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign/inputs/sources
echo "== tests dir"
ls "$R/tests" | head -60
echo "== acceler.* tests referencing selected"
grep -rln 'selected_accelerator\|native_accelerator\|accelerator_session' "$R/tests" "$R/scripts" 2>/dev/null
echo "== placements"
find "$R" -maxdepth 4 -iname '*placement*' | head -40
echo "== p1/p2/p3 gates"
ls "$R/build/student-mini" | head -60
