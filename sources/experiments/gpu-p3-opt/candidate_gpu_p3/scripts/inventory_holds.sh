#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
echo "== work/rebuild"
find "$R/work/rebuild" -maxdepth 2 -type f 2>/dev/null | head -40
echo "== replay/protocol/nano files (resign)"
find "$R" -maxdepth 3 \( -iname '*replay*' -o -iname '*protocol*' -o -iname '*nano*' \) -not -path '*/orfs/*' -not -path '*/third_party/*' 2>/dev/null | head -60
echo "== sources scripts"
ls "$R/inputs/sources/scripts" | grep -i -E 'gpu|protocol|nano' | head -60
echo "== data resources"
ls "$R/inputs/sources/data/resources" 2>/dev/null | grep -i -E 'gpu|protocol|nano' | head -40
echo "== grading evidence"
find "$R/inputs/sources/grading/evidence" -maxdepth 3 2>/dev/null | head -40
