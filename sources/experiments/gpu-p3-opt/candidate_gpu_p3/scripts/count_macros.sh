#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
for q in q0 q1 q2 q3; do
  echo "== $q"
  grep -o 'g_vortex_[a-z0-9_]*' "$R/inputs/block-configs/$q/macro-placement.tcl" | sort | uniq -c
done
echo "== generated configs"
for q in q0 q1 q2 q3; do
  echo "-- $q"
  grep -o 'vortex_[a-z0-9_]*\.lef' "$R/work/blocks_shift/$q/config.mk" 2>/dev/null | sort | uniq -c
done
