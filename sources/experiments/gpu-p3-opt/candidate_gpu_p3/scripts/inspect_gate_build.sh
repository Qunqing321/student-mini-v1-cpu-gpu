#!/usr/bin/env bash
W=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d
echo "== build dir"
ls "$W" | head -30
echo "== completion"
for f in "$W"/completion.json "$W"/run.log "$W"/completion-*.json; do
  [ -f "$f" ] && echo "-- $f" && head -40 "$f"
done
echo "== log around CP"
grep -a -n 'CP has not retired\|Q_SEQNUM\|STUDENT_GPU\|PERF:' /mnt/d/student-mini-v1-gpu-resign/work/gate-case-0-long.log | head -20
echo "== sim process cmd"
ps -eo pid,etime,pcpu,args | grep 'student_mini /mnt/d/student-mini-v1-cpu-gpu-build/inputs/inputs.bin 0 1' | grep -v grep
