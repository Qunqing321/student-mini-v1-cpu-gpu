#!/usr/bin/env bash
L=/mnt/d/student-mini-v1-gpu-resign/work/runs/q2-recovery/q2-diode-only4.log
tail -10 "$L"
echo "---"
grep -a -E 'STUDENT_MINI_DIODE_ONLY_(BEFORE|MID|AFTER)|Number of violations' "$L" | tail -8
echo "---"
ps -eo pid,etime,rss,args --sort=-rss | head -3
free -m | head -2
