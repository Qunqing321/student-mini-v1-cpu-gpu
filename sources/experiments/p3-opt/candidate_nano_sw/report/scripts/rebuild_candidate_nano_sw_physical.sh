#!/usr/bin/env bash
# One-click v2final CPU physical rebuild: 25 registered ROM banks + top + GDS/audit.
# Usage:
#   rebuild_candidate_nano_sw_physical.sh check       # validate pinned tools/inputs/evidence (default)
#   rebuild_candidate_nano_sw_physical.sh bootstrap   # apt install base tools + pinned ORFS/OpenRAM checks
#   rebuild_candidate_nano_sw_physical.sh rebuild     # run 25 banks + top physical flow (hours)
#   rebuild_candidate_nano_sw_physical.sh all         # bootstrap + rebuild + verify
# Environment overrides:
#   ORFS_FLOW=/home/qunqing/OpenROAD-flow-scripts/flow
#   OPENROAD=/home/qunqing/openroad-deb/usr/bin/openroad
#   YOSYS=/home/qunqing/oss-cad-suite/bin/yosys
#   ORFS_DIR=/home/qunqing/orfs-aabf2a
#   OPENRAM_DIR=/home/qunqing/openram-locked
#   CIEL_PDK=/home/qunqing/.ciel/ciel/sky130/versions/120b0bd69c745825a0b8b76f364043a1cd08bb6a/sky130A
#   ORAM_MACRO_DIR=/home/qunqing/oram-work/macro/vortex_sp_32x1024_w4
#   CPU_PHYS_WORK=<default: report/cpu_physical_rebuild_work>
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPORT_ROOT="$(cd "$HERE/.." && pwd)"
CAND="$(cd "$REPORT_ROOT/.." && pwd)"
REPO_ROOT="$(cd "$CAND/../../../.." && pwd)"
INPUTS="$HERE/cpu_physical_rebuild/inputs"
PY="${PYTHON:-python3}"
MODE="${1:-check}"

ORFS_FLOW="${ORFS_FLOW:-/home/qunqing/OpenROAD-flow-scripts/flow}"
ORFS_DIR="${ORFS_DIR:-/home/qunqing/orfs-aabf2a}"
OPENRAM_DIR="${OPENRAM_DIR:-/home/qunqing/openram-locked}"
OPENROAD="${OPENROAD:-/home/qunqing/openroad-deb/usr/bin/openroad}"
YOSYS="${YOSYS:-/home/qunqing/oss-cad-suite/bin/yosys}"
CIEL_PDK="${CIEL_PDK:-/home/qunqing/.ciel/ciel/sky130/versions/120b0bd69c745825a0b8b76f364043a1cd08bb6a/sky130A}"
ORAM_MACRO_DIR="${ORAM_MACRO_DIR:-/home/qunqing/oram-work/macro/vortex_sp_32x1024_w4}"
WORK="${CPU_PHYS_WORK:-$REPORT_ROOT/cpu_physical_rebuild_work}"
export ORFS_FLOW OPENROAD YOSYS CIEL_PDK ORAM_MACRO_DIR WORK INPUTS REPO_ROOT CAND CAND_SCRIPTS="$HERE/cpu_physical_rebuild"
export LD_LIBRARY_PATH="/home/qunqing/openroad-deb/opt/or-tools/lib:/home/qunqing/or-deps/usr/lib/x86_64-linux-gnu:/home/qunqing/or-deps/usr/lib:${LD_LIBRARY_PATH:-}"
export TCL_LIBRARY="${TCL_LIBRARY:-/home/qunqing/or-deps/usr/share/tcltk/tcl8.6}"
export PATH="/home/qunqing/openroad-deb/usr/bin:/home/qunqing/oss-cad-suite/bin:/home/qunqing/hosttools/root/usr/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

say(){ echo "[cpu-physical] $*"; }
die(){ echo "[cpu-physical][ERROR] $*" >&2; exit 1; }

check_inputs(){
  for f in "$INPUTS/bank_constraint.sdc" "$INPUTS/bank_io.tcl" \
           "$INPUTS/top/config.mk" "$INPUTS/top/top_final.v" "$INPUTS/top/macro-blackbox.v" \
           "$INPUTS/top/macro-placement.tcl" "$INPUTS/audit_gds_bankframes.rb" "$INPUTS/klayout_top.lyt"; do
    [ -f "$f" ] || die "missing packaged input: $f"
  done
  for i in $(seq -w 0 24); do
    [ -f "$INPUTS/banks/student_mini_cpu_rom_bank_$i.v" ] || die "missing packaged bank source $i"
  done
  say "packaged v2final inputs OK (25 banks + top netlist + configs)"
}

check_env(){
  local missing=0
  for t in "$OPENROAD" "$YOSYS"; do
    if [ ! -x "$t" ]; then echo "MISSING tool: $t" >&2; missing=1; else say "tool OK: $t"; fi
  done
  for d in "$ORFS_FLOW" "$ORFS_DIR" "$OPENRAM_DIR" "$CIEL_PDK" "$ORAM_MACRO_DIR"; do
    if [ ! -e "$d" ]; then echo "MISSING dependency: $d" >&2; missing=1; else say "dependency OK: $d"; fi
  done
  for p in "$ORAM_MACRO_DIR/vortex_sp_32x1024_w4.lef" \
           "$ORAM_MACRO_DIR/vortex_sp_32x1024_w4_TT_1p8V_25C.lib" \
           "$ORAM_MACRO_DIR/vortex_sp_32x1024_w4.gds"; do
    if [ ! -f "$p" ]; then echo "MISSING OpenRAM macro view: $p (generate with OpenRAM or set ORAM_MACRO_DIR)" >&2; missing=1; fi
  done
  command -v klayout >/dev/null 2>&1 || { echo "MISSING klayout (needed for GDS merge/audit)" >&2; missing=1; }
  command -v "$PY" >/dev/null 2>&1 || { echo "MISSING python3" >&2; missing=1; }
  return $missing
}

bootstrap(){
  if [ "${CPU_PHYS_SKIP_INSTALL:-0}" != "1" ] && command -v apt-get >/dev/null 2>&1; then
    local sudo=""
    [ "$(id -u)" -eq 0 ] || sudo="sudo"
    say "installing base tools via apt-get (set CPU_PHYS_SKIP_INSTALL=1 to skip)"
    $sudo apt-get update -y
    $sudo apt-get install -y --no-install-recommends build-essential git python3 python3-venv curl wget ca-certificates tcl8.6 libtcl8.6 tk8.6
  fi
  if [ ! -d "$ORFS_DIR/.git" ]; then
    say "cloning pinned ORFS/OpenROAD-flow-scripts"
    git clone https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts.git "$ORFS_DIR"
    git -C "$ORFS_DIR" checkout aabf2a397059704f68ddafe7e2c8bd1a0e7c65f5
  fi
  if [ ! -d "$OPENRAM_DIR/.git" ]; then
    say "cloning pinned OpenRAM"
    git clone https://github.com/VLSIDA/OpenRAM.git "$OPENRAM_DIR"
    git -C "$OPENRAM_DIR" checkout b2b069ce119d1488cbe6883b2240bceb5c7ce29a
  fi
  if [ ! -x "$OPENROAD" ] || [ ! -x "$YOSYS" ]; then
    say "OpenROAD/Yosys still missing. Reuse the GPU cleanroom bootstrap (which pins OpenROAD 26Q2, Yosys 0.71+185, sky130A PDK), e.g.:"
    say "  bash $REPO_ROOT/sources/experiments/gpu-p3-opt/candidate_gpu_p3/scripts/cleanroom_bootstrap.sh bootstrap --install-system"
    say "  (OpenROAD deb can be provided with OPENROAD_DEB or OPENROAD_DEB_URL; then re-run this command)"
    [ "${ALLOW_MISSING_TOOLS:-0}" = "1" ] || die "pinned EDA tools not found after bootstrap"
  fi
  if [ ! -e "$CIEL_PDK" ]; then
    say "sky130A PDK missing; run ciel or set CIEL_PDK, e.g. /home/qunqing/venv-openram/bin/ciel enable --pdk-root /home/qunqing/.ciel --pdk-family sky130 120b0bd69c745825a0b8b76f364043a1cd08bb6a"
    [ "${ALLOW_MISSING_TOOLS:-0}" = "1" ] || die "sky130A PDK missing"
  fi
  if [ ! -f "$ORAM_MACRO_DIR/vortex_sp_32x1024_w4.gds" ]; then
    say "OpenRAM SRAM macro views missing at $ORAM_MACRO_DIR; regenerate vortex_sp_32x1024_w4 with the pinned OpenRAM or point ORAM_MACRO_DIR at existing views"
    [ "${ALLOW_MISSING_TOOLS:-0}" = "1" ] || die "OpenRAM macro views missing"
  fi
  check_inputs
  check_env
  say "bootstrap complete"
}

generate_top_config(){
  mkdir -p "$WORK"
  "$PY" - "$INPUTS/top/config.mk" "$INPUTS/top" "$ORAM_MACRO_DIR" "$ORFS_FLOW" "$WORK/top_config.mk" <<'PY'
import sys
from pathlib import Path
src, tops, macro, flow, out = sys.argv[1:]
text = Path(src).read_text()
text = text.replace('/mnt/d/student-mini-v1-cpu-gpu-build/top_final.v', str(Path(tops) / 'top_final.v'))
text = text.replace('/mnt/d/student-mini-v1-cpu-gpu-build/top-nanosw/macro-blackbox.v', str(Path(tops) / 'macro-blackbox.v'))
text = text.replace('/mnt/e/v2_closure/top-nanosw-v2final/macro-placement.tcl', str(Path(tops) / 'macro-placement.tcl'))
text = text.replace('/home/qunqing/oram-work/macro/vortex_sp_32x1024_w4', macro)
text = text.replace('/home/qunqing/OpenROAD-flow-scripts/flow', flow)
Path(out).write_text(text)
print(out)
PY
}

rebuild(){
  check_inputs
  check_env || die "environment incomplete; run '$0 bootstrap' or set the documented overrides"
  mkdir -p "$WORK/bank_logs" "$WORK/audit" "$WORK/gds/logs" "$WORK/gds/top" "$WORK/orfs"
  say "stage 1/6: 25 registered ROM banks (ORFS v2final, 300x300/met4/0.25)"
  CPU_PHYS_WORK="$WORK" ORFS_FLOW="$ORFS_FLOW" OPENROAD="$OPENROAD" YOSYS="$YOSYS" \
    bash "$HERE/cpu_physical_rebuild/bank_flow_v2final.sh"
  say "stage 2/6: 25-bank functional sweep (gatesim, 512 words/bank)"
  ORFS_FLOW="$ORFS_FLOW" CPU_PHYS_WORK="$WORK" "$PY" "$HERE/cpu_physical_rebuild/sweep_physical_banks_v2final.py"
  say "stage 3/6: top route/finish (ORFS v2final, 5200x4600)"
  generate_top_config
  bash "$HERE/cpu_physical_rebuild/top_flow_v2final.sh" route
  say "stage 4/6: antenna repair rounds + finish"
  if [ -f "$HERE/cpu_physical_rebuild/nanosw_antenna_v2final_adapted.py" ]; then
    ORFS_FLOW="$ORFS_FLOW" CPU_PHYS_WORK="$WORK" "$PY" "$HERE/cpu_physical_rebuild/nanosw_antenna_v2final_adapted.py" || true
  fi
  bash "$HERE/cpu_physical_rebuild/top_flow_v2final.sh" finish
  say "stage 5/6: GDS merge + collect physical metrics/audit"
  bash "$HERE/cpu_physical_rebuild/top_gds_v2final.sh"
  ORFS_FLOW="$ORFS_FLOW" CPU_PHYS_WORK="$WORK" "$PY" "$HERE/cpu_physical_rebuild/collect_physical_v2final.py"
  say "stage 6/6: verify packaged evidence"
  "$PY" "$REPORT_ROOT/scripts/verify_candidate_numbers.py"
  say "CPU physical rebuild complete; outputs in $WORK (packaged evidence not overwritten)"
}

verify(){
  check_inputs
  "$PY" "$REPORT_ROOT/scripts/verify_candidate_numbers.py"
  say "packaged v2final CPU physical/A2/D5 evidence verification PASS"
}

case "$MODE" in
  check|--check)
    check_inputs
    if check_env; then say "environment check PASS"; else say "environment check INCOMPLETE (run '$0 bootstrap' or set overrides)"; exit 3; fi
    verify
    ;;
  bootstrap|--bootstrap) bootstrap ;;
  rebuild|--rebuild) rebuild ;;
  verify|--verify) verify ;;
  all|--all) bootstrap; rebuild ;;
  *) echo "usage: $0 {check|bootstrap|rebuild|verify|all}" >&2; exit 2 ;;
esac
