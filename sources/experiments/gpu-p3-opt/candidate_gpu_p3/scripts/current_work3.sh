#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
echo "q2 strip"
tail -8 "$R/work/runs/q2-recovery/fix-strip.log" 2>/dev/null
echo "q0 route"
tail -5 "$R/work/runs/q0-timing/recovery.log" 2>/dev/null
echo "mem"
free -m | head -2
ps -eo pid,etime,rss,args --sort=-rss | head -5
