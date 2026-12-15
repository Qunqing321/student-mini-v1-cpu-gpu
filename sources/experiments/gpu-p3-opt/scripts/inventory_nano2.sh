#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign/inputs/sources
echo "== nano scripts"
for f in export_student_mini_selected_image.py preflight_student_mini_selected_nano.py prepare_student_mini_native_gpu.py run_student_mini_native_gpu.py assemble_student_mini_selected_session.py run_student_mini_native_accelerator.py assemble_student_mini_selected_accelerator_session.py; do
  if [ -f "$R/scripts/$f" ]; then echo "OK $f"; else echo "MISSING $f"; fi
done
echo "== build dirs"
find "$R/build/student-mini" -maxdepth 3 -type d 2>/dev/null | grep -i -E 'nano|native|quality|selected' | head -30
echo "== candidates/audits anywhere in resign"
find /mnt/d/student-mini-v1-gpu-resign -type f \( -name 'candidate.json' -o -name 'audit.json' \) 2>/dev/null | head -20
echo "== cpu package build"
find /mnt/d/student-mini-v1-cpu-gpu-build -maxdepth 5 -type f \( -name 'candidate.json' -o -name 'audit.json' \) 2>/dev/null | head -20
echo "== nano data files"
ls -l /mnt/d/student-mini-v1-cpu-gpu/data/nano 2>/dev/null | head
