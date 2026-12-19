#!/usr/bin/env bash
set -u
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
python3 "$R/scripts/run_power_30.py" \
  --top-completion "$R/work/runs/43082aff9f3673b63d9e993a7f5024b9594de0cc33b2c468808f830554c2a06f/completion.json" \
  --block-completion \
    "$R/work/runs/q0-shift/completion.json" \
    "$R/work/runs/3b5e548feab6024fa3bcf2408c1225b8cd008164a2534336b0fa4072c7f68bb5/completion.json" \
    "$R/work/runs/q2-recovery/completion.json" \
    "$R/work/runs/36cd905a959774577943cfc2d4d3da5766b6619e0dbc5a6a92e8f236d2e46817/completion.json" \
  --top-config "$R/work/top-config/config.mk" \
  --out "$R/work/power-30" \
  --batch-size 10 \
  > "$R/work/runs/power-30.log" 2>&1
