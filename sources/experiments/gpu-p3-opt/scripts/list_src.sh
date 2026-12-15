#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign/inputs/sources
echo "== grading"
find "$R/grading" -maxdepth 3 | head -40
echo "== spec"
ls -l "$R/grading/student-mini/spec.json" 2>/dev/null; head -60 "$R/grading/student-mini/spec.json" 2>/dev/null
echo "== software"
find "$R/software" -maxdepth 2 | head -60
echo "== shared rtl"
ls "$R/shared/rtl" | head -60
echo "== accelerator rtl"
grep -rln 'accelerator' "$R/software" "$R/integration" "$R/shared/rtl" "$R/exercises" 2>/dev/null | head -30
