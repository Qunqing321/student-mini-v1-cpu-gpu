#!/usr/bin/env bash
echo "--- procs"
ps -eo pid,etime,rss,comm,args --sort=-rss | head -12
echo "--- mem"
free -g
echo "--- q0 logs"
ls -lt /mnt/d/student-mini-v1-gpu-resign/work/runs/q0-shift | head -6
echo "--- recovery tail"
tail -5 /mnt/d/student-mini-v1-gpu-resign/work/runs/q0-shift/recovery.log
echo "--- anta3 tail"
tail -5 /mnt/d/student-mini-v1-gpu-resign/work/runs/q0-shift/anta3.log
