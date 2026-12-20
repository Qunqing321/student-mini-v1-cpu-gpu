#!/usr/bin/env bash
# One-click reproduction entry for the latest CPU (candidate_nano_sw v2final)
# + GPU (candidate_gpu_p3 official latency-2) project results.
#
# Default scope (A4.1 one-click): CPU one-click runs evidence verification,
# rebuilds/runs the C.1 host format/config experiment and replays the v2 RTL
# q06 1000-record + Nano console from SHA-pinned packaged assets; GPU one-click
# verifies manifest/seed/input/raw evidence, the 83-check deliverable verifier
# and official log, and in `auto` mode automatically detects the full GPU
# workspace or the IN-TREE offline bundle
# (sources/experiments/gpu-p3-opt/candidate_gpu_p3/evidence/offline_bundle/
#  gpu_official_latency2_workspace_bundle.tar.gz, 759,102,796 bytes,
#  SHA-256 a8b8524c...d2166), hydrates it to /mnt/d/student-mini-v1-gpu-resign
# if absent, runs cleanroom check (auto-bootstrap missing pinned tools unless
# GPU_BOOTSTRAP=0) and executes the complete official latency-2 EDA chain
# (cleanroom check/bootstrap + full-chip STA, final-view gate compile,
# 1000x2 gate replay, Nano 12/12, 30+3 SAIF power) in the same invocation.
# Set GPU_FULL_CHAIN=0 to restrict to staged verification, or pass --full to
# require the full chain.
#
#   bash reproduce_latest.sh
#       One command from tool check/install to full CPU+GPU results when the
#       canonical full GPU workspace (or --bundle / GPU_FINAL_VIEW_BUNDLE) is
#       available; falls back to staged verification only when it is absent.
#   bash reproduce_latest.sh --full
#       Force the full GPU official latency-2 chain (errors if workspace/bundle absent).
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
export GPU_FULL_CHAIN="${GPU_FULL_CHAIN:-auto}"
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
