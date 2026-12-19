#!/usr/bin/env bash
# One-click reproduction entry for the latest CPU (candidate_nano_sw v2final)
# + GPU (candidate_gpu_p3 official latency-2) project results.
#
# Default scope: CPU one-click runs evidence verification, rebuilds/runs the C.1
# host format/config experiment and replays the v2 RTL q06 1000-record + Nano
# console from SHA-pinned packaged assets; GPU staged one-click verifies the
# manifest, seed/input bindings, raw per-record gate evidence, 83-check
# deliverable verifier and official run log.
#
# Full heavy EDA chain (optional, explicit):
#   bash reproduce_latest.sh --full
#       Auto-detects the full GPU workspace (GPU_WORKSPACE or canonical
#       /mnt/d/student-mini-v1-gpu-resign), runs cleanroom_bootstrap.sh check
#       (or bootstrap --install-system when GPU_BOOTSTRAP=1), then runs
#       scripts/reproduce_gpu_optimization.sh official (full-chip STA, final-view
#       gate compile, 1000x2 gate replay, Nano 12/12, power) in one pass.
#   bash reproduce_latest.sh --full-check
#       Runs CPU + GPU staged checks plus the full workspace cleanroom/tool/views
#       environment check (fast; does not run the multi-hour official chain).
#   bash reproduce_latest.sh --with-sqrt5
#       Default scope plus CPU A3 sqrt5 RTL console replay.
#   GPU_FINAL_VIEW_BUNDLE=/path/bundle.tar.gz bash reproduce_latest.sh --full
#       (or --bundle <path>): hydrate the minimal GPU final-view/workspace bundle
#       into /mnt/d/student-mini-v1-gpu-resign if absent, then run the official chain.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export GPU_FULL_CHAIN="${GPU_FULL_CHAIN:-0}"
CPU_ARGS=()
while [ $# -gt 0 ]; do
  case "$1" in
    --full) GPU_FULL_CHAIN=1 ;;
    --full-check) GPU_FULL_CHAIN=check ;;
    --bundle) shift; [ $# -gt 0 ] || { echo "--bundle requires a path" >&2; exit 2; }; export GPU_FINAL_VIEW_BUNDLE="$1" ;;
    --bundle=*) export GPU_FINAL_VIEW_BUNDLE="${1#--bundle=}" ;;
    *) CPU_ARGS+=("$1") ;;
  esac
  shift
done
export GPU_FULL_CHAIN
echo "[latest 1/2] CPU candidate_nano_sw one-click reproduction"
if [ ${#CPU_ARGS[@]} -gt 0 ]; then
  bash "$ROOT/sources/experiments/p3-opt/candidate_nano_sw/report/one_click_reproduce_cpu.sh" "${CPU_ARGS[@]}"
else
  bash "$ROOT/sources/experiments/p3-opt/candidate_nano_sw/report/one_click_reproduce_cpu.sh"
fi
echo "[latest 2/2] GPU candidate_gpu_p3 one-click checks (staged raw/seed/input + optional full EDA mode=$GPU_FULL_CHAIN)"
bash "$ROOT/sources/experiments/gpu-p3-opt/candidate_gpu_p3/one_click_reproduce_gpu.sh"
echo "ALL LATEST CPU+GPU CHECKS PASSED (reproduce_latest.sh)."
