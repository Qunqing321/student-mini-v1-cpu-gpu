#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
echo "== processes"
ps -eo pid,etime,pcpu,rss,args --sort=-rss | head -10
echo "== gate logs"
for o in 0 330 660; do
  echo "-- $o"
  tail -4 "$R/work/gate-case-$o-long.log" 2>/dev/null
done
echo "== protocol shard logs"
for k in 0 1 2; do
  echo "-- shard $k"
  tail -5 "$R/work/protocol-shard$k.log" 2>/dev/null
done
echo "== baseline"
tail -10 "$R/work/protocol-baseline-build.log" 2>/dev/null
echo "== free"
free -m | head -2
