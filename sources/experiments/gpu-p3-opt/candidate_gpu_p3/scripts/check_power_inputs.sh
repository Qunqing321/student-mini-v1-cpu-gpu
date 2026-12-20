#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
for f in \
  "$R/work/runs/q0-shift/config.mk" \
  "$R/work/runs/3b5e548feab6024fa3bcf2408c1225b8cd008164a2534336b0fa4072c7f68bb5/config.mk" \
  "$R/work/runs/q2-recovery/config.mk" \
  "$R/work/runs/36cd905a959774577943cfc2d4d3da5766b6619e0dbc5a6a92e8f236d2e46817/config.mk" \
  "$R/work/top-config/config.mk"; do
  echo "== $f"
  ls -l "$f" 2>/dev/null || echo missing
done
echo "=== SAIF block instances"
zcat /mnt/d/student-mini-v1-cpu-gpu/power/gpu/p1-seed01/window.saif.gz | grep -a -m6 'INSTANCE vortex_physical_top_' 
