#!/usr/bin/env bash
set -euo pipefail
R=/mnt/d/student-mini-v1-gpu-resign
VP="$R/work/optimization/variant_power"
cd "$R"
python3 scripts/run_lat2_power30.py \
  --replays "$VP/replays" --traces "$VP/traces" \
  --out "$VP/power_660" \
  --whiches base scale_only q22_only runtime_inline cand \
  --ordinals 660 --parallel-blocks 4 \
  2>&1 | tee "$VP/logs/power_660.log"
python3 scripts/run_lat2_power30.py \
  --replays "$VP/replays" --traces "$VP/traces" \
  --out "$VP/power_710" \
  --whiches base route_only cand \
  --ordinals 710 --parallel-blocks 4 \
  2>&1 | tee "$VP/logs/power_710.log"
python3 scripts/summarize_variant_power.py
