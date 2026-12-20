#!/usr/bin/env bash
B=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/nano-gpu-sessions/de762ca234faf0af47f867d8362537a7be44887ecb2efe7fc0e26ecba9267ad0
echo "== batch log"
tail -20 /mnt/d/student-mini-v1-gpu-resign/work/nano-gpu-batch.log
echo "== q00 execute child log"
cat "$B/q00-gpu-execute.log" 2>/dev/null | tail -40
echo "== prepared runs"
ls -dt /mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/native-gpu/*/ 2>/dev/null | head -2
P=$(ls -dt /mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/native-gpu/*/ 2>/dev/null | head -1)
echo "P=$P"
find "$P" -maxdepth 2 -name 'completion.json' -o -name 'execute.log' -o -name 'configure.log' -o -name 'kernel.log' -o -name 'compile.log' 2>/dev/null | head -10
for f in configure kernel compile execute; do echo "-- $f"; tail -20 "$P"/*/"$f.log" 2>/dev/null; tail -20 "$P/$f.log" 2>/dev/null; done
