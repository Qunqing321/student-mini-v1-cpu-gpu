#!/usr/bin/env bash
set -u
for f in /mnt/d/student-mini-v1-gpu-resign/work/blocks/q*_*/block.v; do
  echo "== $f"
  grep -m1 '^module ' "$f"
done
echo '== top'
grep -m3 '^module ' /mnt/d/student-mini-v1-gpu-resign/work/gate-netlist/1_2_yosys.fixed.v
