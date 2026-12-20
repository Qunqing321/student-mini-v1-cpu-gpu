#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
echo "== SAIF files"
find "$R/inputs" "$R/work" -iname "*.saif" 2>/dev/null | head -20
echo "== 30 workload names"
find "$R/inputs" -maxdepth 3 -type d | grep -i -E "power|workload|saif|trace" | head -20
echo "== power scripts"
ls "$R/sources/scripts" 2>/dev/null | grep -i power | head
ls "$R/scripts" | grep -i power | head
echo "== gpu power evidence"
find "$R" -maxdepth 4 -iname "*power*" -not -path "*/third_party/*" 2>/dev/null | head -20
