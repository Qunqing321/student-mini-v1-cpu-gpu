#!/usr/bin/env bash
echo "== simulators"
ps -eo pid,ppid,etime,pcpu,rss,args | grep 'student_mini /mnt/d/student-mini-v1-cpu-gpu-build/inputs/inputs.bin' | grep -v grep
echo "== logs"
for o in 0 330 660; do echo -n "$o "; tail -1 "/mnt/d/student-mini-v1-gpu-resign/work/gate-case-$o-long.log"; done
echo "== markers"
for o in 0 330 660; do echo -n "$o "; grep -a -c 'STUDENT_GPU_COMPLETE' "/mnt/d/student-mini-v1-gpu-resign/work/gate-case-$o-long.log" 2>/dev/null; done
