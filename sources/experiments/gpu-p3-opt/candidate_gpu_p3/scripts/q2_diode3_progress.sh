#!/usr/bin/env bash
L=/mnt/d/student-mini-v1-gpu-resign/work/runs/q2-recovery/q2-diode-only3.log
grep -a "STUDENT_MINI|Number of violations|ANT-" "$L" | tail -12
grep -a -E "STUDENT_MINI|Number of violations|ANT-" "$L" | tail -12
echo "== procs"
ps -eo pid,etime,rss,args --sort=-rss | head -3
free -m | head -2
