#!/usr/bin/env bash
# A4 verification entry point (works in WSL/Linux or via python3 on Windows).
# It verifies the packaged evidence and prints the full rebuild entry points.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPORT_ROOT="$(cd "$HERE/.." && pwd)"
REPO_ROOT="${REPO_ROOT:-/mnt/d/student-mini-v1-cpu-gpu}"
CAND="$REPO_ROOT/sources/experiments/p3-opt/candidate_nano_sw"

echo "[1/3] verify all candidate numbers and ablations"
python3 "$HERE/verify_all.py"

echo "[2/3] verify report files and evidence hashes"
python3 "$HERE/collect_evidence.py" || python "$HERE/collect_evidence.py"

echo "[3/3] full rebuild entry points (run in order when toolchain is available):"
cat <<'EOF'
  python sources/experiments/p3-opt/candidate_nano_sw/build_candidate.py --image-dir <selected-native-image> --baseline-input-dir <regenerated-inputs> --output <work>
  bash /mnt/d/student-mini-v1-cpu-gpu-build/run_nanosw_banks.sh
  python sources/experiments/p3-opt/candidate_nano_sw/nanosw_boundary_ref_trace_build.py
  bash /mnt/d/student-mini-v1-cpu-gpu-build/run_nanosw_boundary_sim.sh
  python sources/experiments/p3-opt/candidate_nano_sw/verify_boundary_1000.py
  python sources/experiments/p3-opt/candidate_nano_sw/collect_top_physical.py
  python sources/experiments/p3-opt/candidate_nano_sw/nanosw_power.py
  python sources/experiments/p3-opt/candidate_nano_sw/verify_routed10_1000.py  # after routed replay completes
  python sources/experiments/p3-opt/candidate_nano_sw/report/scripts/extract_candidate_cpu_records.py
EOF
echo "note: v2final closure is PROMOTE (v2final routed weather 1000 + q00..q11 12/12 PASS); full rebuild requires external LiteX/VexRiscv/ORFS/OpenRAM environment."
