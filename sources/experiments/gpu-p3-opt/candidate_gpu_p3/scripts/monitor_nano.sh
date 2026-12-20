#!/usr/bin/env bash
B=$(ls -dt /mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/nano-gpu-sessions/*/ 2>/dev/null | head -1)
echo "batch=$B"
echo "== batch log"
tail -8 /mnt/d/student-mini-v1-gpu-resign/work/nano-gpu-batch3.log
echo "== files"
ls "$B" 2>/dev/null | tail -10
echo "== q00 execute"
tail -3 "$B/q00-gpu-execute.log" 2>/dev/null
echo "== latest prepare"
P=$(ls -dt /mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/native-gpu/*/ 2>/dev/null | head -1)
echo "P=$P"
R=$(ls -dt "$P"/simx-*/ 2>/dev/null | head -1)
echo "R=$R"
for f in configure kernel compile execute; do echo "-- $f"; tail -2 "$R/$f.log" 2>/dev/null; done
echo "== gate"
for o in 0 330 660; do echo -n "$o "; tail -1 /mnt/d/student-mini-v1-gpu-resign/work/gate-case-$o-long.log; done
