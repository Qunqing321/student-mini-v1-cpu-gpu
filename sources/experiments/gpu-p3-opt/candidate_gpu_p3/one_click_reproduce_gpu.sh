#!/usr/bin/env bash
# Staged-package one-click GPU verification for GPU-P3-A1-fast-rne-route-zero.
# Verifies the manifest/promotion/version-binding/key numbers, then runs the
# staged-layout 83-check deliverable verifier and checks the official run log.
# Full clean-room STA/replay/power rerun requires the complete workspace
# (work/, candidate/, mounted final views, OpenROAD/ORFS/toolchain) described
# in report/GPU_REPORT.md section 1.3; the staged scripts/ archive is included.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON:-python3}"
if ! command -v "$PY" >/dev/null 2>&1; then
  echo "[setup] python3 is required for GPU evidence verification" >&2
  exit 2
fi
echo "[GPU 1/4] verify staged manifest, promotion gates, version binding and key numbers"
"$PY" "$HERE/verify_staging.py"
echo "[GPU 2/4] run staged-layout 83-check deliverable verifier"
"$PY" "$HERE/scripts/verify_gpu_deliverables_staged.py"
echo "[GPU 3/4] verify official latency-2 run log"
grep -q "Official latency-2 GPU reproduction complete." "$HERE/evidence/logs/official_reproduce_20261219.log"
grep -q "EXIT=0" "$HERE/evidence/logs/official_reproduce_20261219.log"
echo "PASS official_reproduce_20261219.log ends with EXIT=0"
echo "[GPU 4/4] check raw per-record evidence presence"
test -f "$HERE/evidence/raw/board_baseline/records/0000-c0.json"
test -f "$HERE/evidence/raw/board_candidate_p3fast/records/0000-c0.json"
test -f "$HERE/evidence/raw/nano_rtl_candidate/summary.json"
test -f "$HERE/evidence/q2_net_endpoint_fields.rpt"
echo "PASS raw per-record RTL board/Nano evidence present"
echo "ALL GPU STAGED CHECKS PASSED (one-click GPU reproduction)."
if [ -f "$HERE/work/optimization/inputs.bin" ] && [ -f "$HERE/candidate/gpu-p3/student_mini.cu" ]; then
  echo "[GPU extra] full workspace detected; run scripts/reproduce_gpu_optimization.sh verify|official for heavy modes"
fi
