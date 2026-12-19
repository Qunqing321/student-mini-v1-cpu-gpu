#!/usr/bin/env bash
# One-click reproduction entry for the latest CPU (candidate_nano_sw v2final)
# + GPU (candidate_gpu_p3 official latency-2) project results.
#
# Scope: CPU one-click runs evidence verification, rebuilds/runs the C.1 host
# format/config experiment and replays the v2 RTL q06 1000-record + Nano console
# from SHA-pinned packaged assets; GPU staged one-click verifies the manifest,
# seed/input bindings, raw per-record gate evidence, 83-check deliverable
# verifier and official run log.  The full GPU EDA official chain (STA / final
# view gate compile / 1000x2 gate replay / 30+3 power) requires the original
# workspace/final views and OpenROAD/ORFS/Vortex; opt in with
# GPU_WORKSPACE=<workspace> bash reproduce_latest.sh.
#
# Usage:
#   bash reproduce_latest.sh                 # CPU one-click + GPU staged one-click
#   bash reproduce_latest.sh --with-sqrt5    # also replay CPU A3 sqrt5 RTL console
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
echo "[latest 1/2] CPU candidate_nano_sw one-click reproduction"
bash "$ROOT/sources/experiments/p3-opt/candidate_nano_sw/report/one_click_reproduce_cpu.sh" "$@"
echo "[latest 2/2] GPU candidate_gpu_p3 staged one-click verification (raw per-record + seed/input checks)"
bash "$ROOT/sources/experiments/gpu-p3-opt/candidate_gpu_p3/one_click_reproduce_gpu.sh"
echo "ALL LATEST CPU+GPU CHECKS PASSED (reproduce_latest.sh)."
