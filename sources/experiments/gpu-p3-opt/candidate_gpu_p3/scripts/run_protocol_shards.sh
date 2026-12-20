#!/usr/bin/env bash
set -u
R=/mnt/d/student-mini-v1-gpu-resign
W=$R/inputs/sources/build/student-mini/gpu-protocol-rtl/07b8703a56bc3337a672f3bd3d190eefd2be74f10271c12f8baa15c4ecded9fa
V=$R/inputs/sources
ORDS="$(seq -s ' ' 300 329) $(seq -s ' ' 630 659) $(seq -s ' ' 960 989)"
cd "$V"
for k in 0 1 2; do
  python3 scripts/run_student_mini_gpu_protocol_rtl.py --vectors /mnt/d/student-mini-v1-cpu-gpu/data/golden/vectors.jsonl \
    run --work "$W" --ordinals $ORDS --shard "$k" --shards 3 \
    > "$R/work/protocol-shard$k.log" 2>&1 &
done
wait
echo ALL_PROTOCOL_SHARDS_DONE
for k in 0 1 2; do
  echo "== shard $k"
  tail -2 "$R/work/protocol-shard$k.log"
done
