#!/usr/bin/env bash
set -euo pipefail
R=/mnt/d/student-mini-v1-gpu-resign
OUT="$R/work/optimization/ablation"
LOG="$R/work/optimization/ablation_full_1000_logs"
mkdir -p "$LOG"
seq 0 999 > "$R/work/optimization/all_1000_ordinals.txt"
cd "$R"
for v in scale_only q22_only route_only runtime_inline; do
  (
    python3 scripts/run_gpu_ablation.py --variants "$v" \
      --ordinals-file work/optimization/all_1000_ordinals.txt \
      --out work/optimization/ablation --workers 3 \
      > "$LOG/$v.log" 2>&1
    echo "DONE $v" >> "$LOG/done.log"
  ) &
done
wait
echo ALL_DONE >> "$LOG/done.log"
