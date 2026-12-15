#!/usr/bin/env bash
set -u
R=/mnt/d/student-mini-v1-gpu-resign
B=$R/inputs/sources/build/student-mini/gpu-platform-rtl/bab05b8d5d89bc7f2799d4a9a6d29a3c4fc0c233e86a7fbab13aa0faa6cfc21f
ORDS="$(seq -s ' ' 300 329) $(seq -s ' ' 630 659) $(seq -s ' ' 960 989)"
cd "$R/inputs/sources"
for k in 0 1 2; do
  python3 scripts/run_student_mini_gpu_platform_rtl.py run --work "$B" --ordinals $ORDS --shard "$k" --shards 3 \
    > "$R/work/baseline-shard$k.log" 2>&1 &
done
wait
echo ALL_BASELINE_SHARDS_DONE
for k in 0 1 2; do echo "== $k"; tail -2 "$R/work/baseline-shard$k.log"; done
