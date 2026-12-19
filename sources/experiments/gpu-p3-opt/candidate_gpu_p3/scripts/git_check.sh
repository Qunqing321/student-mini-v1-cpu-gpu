#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign/inputs/sources
echo "== git status"
git -C "$R" status --short | head -30
echo "== git log for missing scripts"
git -C "$R" log --all --oneline -- scripts/run_student_mini_native_accelerator.py scripts/assemble_student_mini_selected_accelerator_session.py shared/python/soc_ai_labs/deepseek_v32.py | head -30
echo "== git ls-files"
git -C "$R" ls-files | grep -E 'accelerator|deepseek|native-quality' | head -30
echo "== branches"
git -C "$R" branch -a
echo "== dangling/unreachable commits"
git -C "$R" fsck --lost-found 2>/dev/null | head -20
