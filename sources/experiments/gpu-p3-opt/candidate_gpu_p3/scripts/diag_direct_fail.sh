#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
echo "== chain log"
tail -30 "$R/work/runs/q0-timing/direct-chain.log" 2>/dev/null
echo "== direct pull log"
tail -30 "$R/work/runs/q0-timing/direct-pull.log" 2>/dev/null
echo "== q2 round4"
L=$R/work/runs/q2-recovery/q2-diode-only5.log
tail -8 "$L" 2>/dev/null
grep -a -E 'STUDENT_MINI_DIODE_ONLY_(BEFORE|MID|AFTER)' "$L" 2>/dev/null | tail -4
echo "== mem"
free -m | head -2
ps -eo pid,etime,rss,args --sort=-rss | head -4
