#!/usr/bin/env bash
cd /mnt/d/student-mini-v1-gpu-resign/work
for o in 0 330 660; do
  if [ -f "gate-case-$o-long.log" ]; then
    mv "gate-case-$o-long.log" "gate-case-$o-partial-1.8B.log"
  fi
done
ls -l gate-case-*-partial-1.8B.log
