#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
echo "== q0 eco files"
ls -lt "$R/work/runs/q0-shift/eco" 2>/dev/null | head -6
echo "== q0 log"
tail -5 "$R/work/runs/q0-shift/eco-aggressive.log" 2>/dev/null
echo "== q2 fullobs tail"
tail -6 "$R/work/runs/q2-recovery/fix-fullobs.log" 2>/dev/null
echo "== procs"
ps -eo pid,etime,rss,args --sort=-rss | head -6
echo "== mem"
free -m | head -2
