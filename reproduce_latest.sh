#!/usr/bin/env bash
# One-click reproduction entry for the latest CPU (candidate_nano_sw v2final)
# + GPU (candidate_gpu_p3 official latency-2) project results.
#
# Usage:
#   bash reproduce_latest.sh                 # CPU one-click + GPU staged one-click
#   bash reproduce_latest.sh --with-sqrt5    # also replay CPU A3 sqrt5 RTL console
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
echo "[latest 1/2] CPU candidate_nano_sw one-click reproduction"
bash "$ROOT/sources/experiments/p3-opt/candidate_nano_sw/report/one_click_reproduce_cpu.sh" "$@"
echo "[latest 2/2] GPU candidate_gpu_p3 staged one-click verification"
bash "$ROOT/sources/experiments/gpu-p3-opt/candidate_gpu_p3/one_click_reproduce_gpu.sh"
echo "ALL LATEST CPU+GPU CHECKS PASSED (reproduce_latest.sh)."
