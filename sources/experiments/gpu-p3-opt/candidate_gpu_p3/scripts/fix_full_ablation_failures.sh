#!/usr/bin/env bash
set -euo pipefail
R=/mnt/d/student-mini-v1-gpu-resign
cd "$R"
rm -f work/optimization/ablation/scale_only/records/0074-c0.json \
      work/optimization/ablation/scale_only/records/0185-c0.json \
      work/optimization/ablation/scale_only/records/0637-c0.json \
      work/optimization/ablation/scale_only/records/0958-c0.json \
      work/optimization/ablation/q22_only/records/0083-c0.json \
      work/optimization/ablation/q22_only/records/0857-c0.json
python3 scripts/run_gpu_ablation.py --variants scale_only,q22_only \
  --ordinals-file work/optimization/all_1000_ordinals.txt \
  --out work/optimization/ablation --workers 6 \
  2>&1 | tee work/optimization/ablation_full_1000_logs/rerun_failed.log
