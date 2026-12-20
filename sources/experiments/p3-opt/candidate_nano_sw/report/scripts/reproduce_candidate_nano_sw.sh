#!/usr/bin/env bash
# Unified A4 verification / host-experiment / sqrt5-RTL entry point.
# Usage:
#   reproduce_candidate_nano_sw.sh verify        # packaged checks (default)
#   reproduce_candidate_nano_sw.sh host-c1       # C.1 host format/config experiment (needs gcc)
#   reproduce_candidate_nano_sw.sh open-q-sqrt5  # re-run A3 sqrt5 v2 RTL console (external RTL binary)
#   reproduce_candidate_nano_sw.sh all           # verify + host-c1 + open-q-sqrt5 when available
#   reproduce_candidate_nano_sw.sh one-click     # full one-click verify + host-c1 + packaged q06 RTL replay
#   reproduce_candidate_nano_sw.sh rebuild-info  # print full hardware rebuild entry points
#   reproduce_candidate_nano_sw.sh rebuild-physical [check|bootstrap|rebuild|all]  # one-click physical rebuild entry
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPORT_ROOT="$(cd "$HERE/.." && pwd)"
REPO_ROOT="${REPO_ROOT:-$(cd "$HERE/../../../../../.." && pwd)}"
CAND="$REPO_ROOT/sources/experiments/p3-opt/candidate_nano_sw"
PY="${PYTHON:-python3}"
if ! command -v "$PY" >/dev/null 2>&1; then PY=python; fi
MODE="${1:-verify}"

run_verify() {
  echo "[verify 1/3] candidate numbers / ablations / evidence index"
  "$PY" "$HERE/verify_all.py"
  echo "[verify 2/3] candidate numbers (explicit)"
  "$PY" "$HERE/verify_candidate_numbers.py"
  echo "[verify 3/3] baseline package integrity"
  if [ -f "$REPO_ROOT/verify_release.py" ]; then
    (cd "$REPO_ROOT" && "$PY" verify_release.py)
  fi
}

run_host_c1() {
  echo "[host-c1] pre-registered C.1 host format/config experiment"
  "$PY" "$HERE/../measurements/c1_experiments/run_c1_experiment.py" --cc "${CC:-gcc}"
}

print_rebuild() {
  cat <<'EOF'
One-click v2final CPU physical rebuild (packaged 25 bank sources + top netlist/config + ORFS/antenna/GDS scripts):
  bash sources/experiments/p3-opt/candidate_nano_sw/report/scripts/rebuild_candidate_nano_sw_physical.sh check
  bash sources/experiments/p3-opt/candidate_nano_sw/report/scripts/rebuild_candidate_nano_sw_physical.sh bootstrap
  bash sources/experiments/p3-opt/candidate_nano_sw/report/scripts/rebuild_candidate_nano_sw_physical.sh all
Full software/ROM/rebuild entry points (run in order when toolchain is available):
  python sources/experiments/p3-opt/candidate_nano_sw/build_candidate.py --image-dir <selected-native-image> --baseline-input-dir <regenerated-inputs> --output <work>
  bash /mnt/d/student-mini-v1-cpu-gpu-build/run_nanosw_banks.sh
  python sources/experiments/p3-opt/candidate_nano_sw/nanosw_boundary_ref_trace_build.py
  bash /mnt/d/student-mini-v1-cpu-gpu-build/run_nanosw_boundary_sim.sh
  python sources/experiments/p3-opt/candidate_nano_sw/verify_boundary_1000.py
  python sources/experiments/p3-opt/candidate_nano_sw/collect_top_physical.py
  python sources/experiments/p3-opt/candidate_nano_sw/nanosw_power.py
  python sources/experiments/p3-opt/candidate_nano_sw/verify_routed10_1000.py
  python sources/experiments/p3-opt/candidate_nano_sw/report/scripts/extract_candidate_cpu_records.py
EOF
  echo "note: v2final closure is PROMOTE (v2final routed weather 1000 + q00..q11 12/12 PASS); the physical one-click script bootstraps apt base packages and checks/hints pinned ORFS/OpenROAD/Yosys/OpenRAM/PDK/KLayout dependencies."
}

case "$MODE" in
  verify|--verify)
    run_verify
    ;;
  host-c1|--host-c1)
    run_host_c1
    ;;
  open-q-sqrt5|--open-q-sqrt5)
    bash "$HERE/run_open_q_sqrt5_rtl.sh"
    ;;
  all|--all)
    run_verify
    run_host_c1
    if [ -x "${VCPU_BOUNDARY_REPLAY:-/mnt/e/sram_uarthack/rtl_v2/obj/Vcpu_boundary_replay}" ]; then
      bash "$HERE/run_open_q_sqrt5_rtl.sh"
    else
      echo "skip open-q-sqrt5: external v2 RTL binary not found (set VCPU_BOUNDARY_REPLAY to run)"
    fi
    print_rebuild
    ;;
  one-click|--one-click)
    bash "$HERE/../one_click_reproduce_cpu.sh" "${2:-}"
    ;;
  rebuild-info|--rebuild-info)
    print_rebuild
    ;;
  rebuild-physical|--rebuild-physical)
    bash "$HERE/rebuild_candidate_nano_sw_physical.sh" "${2:-check}"
    ;;
  *)
    echo "usage: $0 [verify|host-c1|open-q-sqrt5|all|one-click|rebuild-info|rebuild-physical [check|bootstrap|rebuild|all]]" >&2
    exit 2
    ;;
esac
