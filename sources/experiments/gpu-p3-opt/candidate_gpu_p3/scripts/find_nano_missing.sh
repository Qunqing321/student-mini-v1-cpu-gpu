#!/usr/bin/env bash
echo "== deepseek_v32"
find /mnt/d /mnt/c/Users/admin/Downloads /home/qunqing -name 'deepseek_v32.py' 2>/dev/null | head -20
echo "== accelerator scripts"
find /mnt/d /mnt/c/Users/admin/Downloads /home/qunqing -name 'run_student_mini_native_accelerator.py' -o -name 'assemble_student_mini_selected_accelerator_session.py' 2>/dev/null | head -20
echo "== native-quality dirs"
find /mnt/d /mnt/c/Users/admin/Downloads /home/qunqing -type d -name 'native-quality' 2>/dev/null | head -20
echo "== validation-selection"
find /mnt/d /mnt/c/Users/admin/Downloads /home/qunqing -name 'validation-selection.json' 2>/dev/null | head -20
echo "== audit.json candidates"
find /mnt/d /mnt/c/Users/admin/Downloads /home/qunqing -path '*native*' -name 'audit.json' 2>/dev/null | head -20
echo "== archives with nano"
find /mnt/d /mnt/c/Users/admin/Downloads -maxdepth 5 \( -name '*.tar*' -o -name '*.zip' -o -name '*.7z' \) 2>/dev/null | grep -i -E 'nano|open-soc|student' | head -20
