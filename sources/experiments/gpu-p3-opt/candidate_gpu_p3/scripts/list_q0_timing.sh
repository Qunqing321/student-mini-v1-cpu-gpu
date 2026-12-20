#!/usr/bin/env bash
Q=/mnt/d/student-mini-v1-gpu-resign/work/runs/q0-timing
for f in "$Q"/*.log; do
  echo "== $(basename "$f") $(stat -c %s "$f")"
done
echo "=== r2r"
grep -a -n 'worst slack\|slack\|r2r' "$Q/grt-r2r.log" 2>/dev/null | tail -20
