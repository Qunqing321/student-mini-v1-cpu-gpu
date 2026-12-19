#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
for o in 0 330 660; do
  timeout 7200 bash "$R/scripts/run_gate_direct.sh" "$o" > "$R/work/gate-case-$o-long.log" 2>&1 &
done
wait
echo ALL_GATE_CASES_DONE
for o in 0 330 660; do
  echo "== $o"
  grep -a 'STUDENT_GPU\|PERF:' "$R/work/gate-case-$o-long.log" | tail -5
done
