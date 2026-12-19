#!/usr/bin/env bash
set -euo pipefail
R=/mnt/d/student-mini-v1-gpu-resign
VP="$R/work/optimization/variant_power"
mkdir -p "$VP/traces" "$VP/replays" "$VP/logs"
ln -sfn "$R/work/planA_flat/activity_lat2_traces/base" "$VP/traces/base"
ln -sfn "$R/work/planA_flat/activity_lat2_traces/cand" "$VP/traces/cand"
for w in base cand; do
  for o in 0000 0330 0660; do
    if [ ! -e "$VP/replays/$w-$o" ]; then
      ln -s "/mnt/e/planA_gate_lat2_full/replays/$w-$o" "$VP/replays/$w-$o"
    fi
  done
done
cd "$R"
python3 scripts/run_lat2_gate_replays.py \
  --traces "$VP/traces" \
  --engine /mnt/e/planA_gate_lat2_full/gatesim \
  --program /mnt/e/planA_gate_lat2_full/program \
  --out "$VP/replays" \
  --jobs scale_only:660 q22_only:660 runtime_inline:660 route_only:710 base:710 cand:710 \
  --parallel 6 --timeout 7200 \
  2>&1 | tee "$VP/logs/replays_variant_subset.log"
