#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
echo "== protocol shards"
for k in 0 1 2; do
  echo "shard $k"
  tail -2 "$R/work/protocol-shard$k.log" 2>/dev/null
done
echo "== baseline build"
tail -4 "$R/work/protocol-baseline-build.log" 2>/dev/null
echo "== gate"
for o in 0 330 660; do
  echo -n "$o "
  tail -1 "$R/work/gate-case-$o-long.log" 2>/dev/null
done
echo "== mem"
ps -eo pid,etime,rss,args --sort=-rss | head -6
free -m | head -2
