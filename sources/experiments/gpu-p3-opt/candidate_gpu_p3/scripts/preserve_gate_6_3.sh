#!/usr/bin/env bash
cd /mnt/d/student-mini-v1-gpu-resign/work
for o in 0 330 660; do
  if [ -f "gate-case-$o-long.log" ]; then
    mv "gate-case-$o-long.log" "gate-case-$o-partial-6.3B.log"
  fi
done
ls -l gate-case-*-partial-6.3B.log
for o in 0 330 660; do
  echo -n "$o markers="
  grep -a -c 'STUDENT_GPU_COMPLETE' "gate-case-$o-partial-6.3B.log"
  echo -n "$o last="
  tail -1 "gate-case-$o-partial-6.3B.log"
done
