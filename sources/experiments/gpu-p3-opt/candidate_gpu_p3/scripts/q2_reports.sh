#!/usr/bin/env bash
D=/mnt/d/student-mini-v1-gpu-resign/work/orfs/reports/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2
ls -lt "$D" | head -40
echo "== counts =="
for f in "$D"/*drc*; do
  [ -f "$f" ] || continue
  n=$(grep -c 'violation type' "$f")
  echo "$n $(stat -c %y "$f") $(basename "$f")"
done | sort -k3
echo "== completion =="
cat /mnt/d/student-mini-v1-gpu-resign/work/runs/q2-recovery/completion.json 2>/dev/null
echo
echo "== run dir =="
ls -lt /mnt/d/student-mini-v1-gpu-resign/work/runs/q2-recovery | head -20
