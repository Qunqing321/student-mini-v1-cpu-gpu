#!/usr/bin/env bash
# Staged-package one-click GPU verification for GPU-P3-A1-fast-rne-route-zero.
# Verifies manifest/promotion/version-binding/key numbers, runs the staged-layout
# 83-check deliverable verifier, checks the official run log, and verifies raw
# per-record evidence completeness plus seed/input bindings.
# Full clean-room STA/replay/power rerun requires the complete workspace
# (work/, candidate/, mounted final views, OpenROAD/ORFS/toolchain) described
# in report/GPU_REPORT.md section 1.3; opt in with
# GPU_WORKSPACE=<workspace> bash one_click_reproduce_gpu.sh .
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON:-python3}"
if ! command -v "$PY" >/dev/null 2>&1; then
  echo "[setup] python3 is required for GPU evidence verification" >&2
  exit 2
fi
FULL_MODE="${GPU_FULL_CHAIN:-0}"
BUNDLE="${GPU_FINAL_VIEW_BUNDLE:-}"
DEFAULT_BUNDLE="$HERE/evidence/offline_bundle/gpu_official_latency2_workspace_bundle.tar.gz"
CANONICAL_BUNDLE="/mnt/e/planA_gate_lat2_full/offline_bundle/gpu_official_latency2_workspace_bundle.tar.gz"
while [ $# -gt 0 ]; do
  case "$1" in
    --full) FULL_MODE=1 ;;
    --full-check) FULL_MODE=check ;;
    --staged) FULL_MODE=0 ;;
    --bundle) shift; [ $# -gt 0 ] || { echo "--bundle requires a path" >&2; exit 2; }; BUNDLE="$1" ;;
    --bundle=*) BUNDLE="${1#--bundle=}" ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done
if [ -z "$BUNDLE" ] && [ -f "$DEFAULT_BUNDLE" ]; then BUNDLE="$DEFAULT_BUNDLE"; fi
FULL_WS="${GPU_WORKSPACE:-/mnt/d/student-mini-v1-gpu-resign}"
if [ -z "$BUNDLE" ] && [ -f "$CANONICAL_BUNDLE" ]; then BUNDLE="$CANONICAL_BUNDLE"; fi
if [ "$FULL_MODE" = "auto" ]; then
  if [ -f "$FULL_WS/work/optimization/inputs.bin" ] && [ -f "$FULL_WS/scripts/reproduce_gpu_optimization.sh" ]; then
    FULL_MODE=1
    echo "[GPU auto] canonical full workspace detected; enabling full official latency-2 EDA chain"
  elif [ -n "$BUNDLE" ] && [ -f "$BUNDLE" ]; then
    FULL_MODE=1
    echo "[GPU auto] offline workspace bundle detected ($BUNDLE); enabling full official latency-2 EDA chain"
  else
    echo "[GPU auto] full workspace/final views not present; running staged verification only (set GPU_WORKSPACE or --bundle for full EDA chain)"
    FULL_MODE=0
  fi
fi
echo "[GPU 1/5] verify staged manifest, promotion gates, version binding and key numbers"
"$PY" "$HERE/verify_staging.py"
echo "[GPU 2/5] run staged-layout 83-check deliverable verifier"
"$PY" "$HERE/scripts/verify_gpu_deliverables_staged.py"
echo "[GPU 3/5] verify official latency-2 run log"
grep -q "Official latency-2 GPU reproduction complete." "$HERE/evidence/logs/official_reproduce_20261219.log"
grep -q "EXIT=0" "$HERE/evidence/logs/official_reproduce_20261219.log"
echo "PASS official_reproduce_20261219.log ends with EXIT=0"
echo "[GPU 4/5] check raw per-record RTL board/Nano + gate replay evidence presence"
"$PY" - "$HERE" <<'PY'
import json, sys
from pathlib import Path
root = Path(sys.argv[1])
raw = root / 'evidence/raw'
gate = raw / 'gate_full_replay'
ngate = raw / 'nano_gate_full'
assert len(list(gate.glob('base-0*'))) == 1000 and len(list(gate.glob('cand-0*'))) == 1000
for p in gate.iterdir():
    for fn in ('replay_record.json', 'gatesim.json', 'gatesim.log'):
        assert (p / fn).is_file(), (p, fn)
assert len(list(ngate.glob('q??'))) == 12
for p in ngate.iterdir():
    for fn in ('replay_record.json', 'gatesim.json', 'gatesim.log'):
        assert (p / fn).is_file(), (p, fn)
board_count = 0
for bd in ('board_baseline', 'board_candidate_p3fast'):
    files = sorted((raw / bd / 'records').glob('*.json'))
    assert len(files) == 1000, (bd, len(files))
    for p in files:
        r = json.loads(p.read_text(encoding='utf-8'))
        assert 'seed' in r and 'input_sha256' in r, p
        board_count += 1
nano_count = 0
for sub in ('nano_rtl_baseline', 'nano_rtl_candidate', 'nano_simx_baseline', 'nano_simx_candidate'):
    files = sorted((raw / sub / 'records').glob('*.json'))
    assert len(files) == 12, (sub, len(files))
    for p in files:
        r = json.loads(p.read_text(encoding='utf-8'))
        assert 'seed' in r and 'input_sha256' in r and 'input_image_sha256' in r, p
        nano_count += 1
gate_sum = json.loads((root / 'evidence/official_latency2_evidence/gate/replay_full_verified_summary.json').read_text(encoding='utf-8'))
assert len(gate_sum.get('rows', [])) == 2000 and all('seed' in r and 'input_sha256' in r for r in gate_sum['rows'])
ab = [json.loads(l) for l in (root / 'evidence/ablation_full_summary/ablation.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
assert len(ab) == 4000 and all('seed' in r and 'input_sha256' in r for r in ab)
print(f'PASS raw evidence: board={board_count} nano={nano_count} gate_traces=2000 nano_gate=12 ablation_rows={len(ab)}; seed/input_sha256 bound')
PY
echo "[GPU 5/5] check optional full workspace / full official chain (mode=$FULL_MODE)"
if [ "$FULL_MODE" != "0" ]; then
  if [ ! -f "$FULL_WS/work/optimization/inputs.bin" ] && [ -n "$BUNDLE" ] && [ -f "$BUNDLE" ]; then
    echo "[GPU full] hydrating minimal workspace bundle into $FULL_WS"
    MF="$HERE/evidence/offline_bundle/workspace_bundle_manifest.json"
    if [ -f "$MF" ]; then
      "$PY" "$HERE/scripts/gpu_offline_bundle.py" verify --bundle "$BUNDLE" --manifest "$MF"
    else
      "$PY" "$HERE/scripts/gpu_offline_bundle.py" verify --bundle "$BUNDLE"
    fi
    mkdir -p "$FULL_WS"
    "$PY" "$HERE/scripts/gpu_offline_bundle.py" hydrate --bundle "$BUNDLE" --dest "$FULL_WS"
    if [ ! -d "$FULL_WS/candidate/gpu-p3" ]; then
      mkdir -p "$FULL_WS/candidate/gpu-p3"
      cp -f "$HERE/source/"* "$FULL_WS/candidate/gpu-p3/"
    fi
    if [ ! -d "$FULL_WS/integration" ]; then mkdir -p "$FULL_WS/integration"; fi
  fi
  if [ ! -f "$FULL_WS/scripts/cleanroom_bootstrap.sh" ] || [ ! -f "$FULL_WS/work/optimization/inputs.bin" ]; then
    echo "[GPU full][ERROR] full workspace not found at $FULL_WS" >&2
    echo "[GPU full][ERROR] provide a minimal workspace bundle via --bundle <tar.gz> or GPU_FINAL_VIEW_BUNDLE=<tar.gz> (pack it with scripts/gpu_offline_bundle.py pack), or set GPU_WORKSPACE=<path> and retry" >&2
    exit 3
  fi
  echo "[GPU full] using full workspace: $FULL_WS"
  if [ "$FULL_MODE" = "check" ]; then
    bash "$FULL_WS/scripts/cleanroom_bootstrap.sh" check
    echo "[GPU full-check] cleanroom tools/inputs/final views check PASS"
  else
    if [ "${GPU_BOOTSTRAP:-0}" = "1" ]; then
      bash "$FULL_WS/scripts/cleanroom_bootstrap.sh" bootstrap --install-system
    else
      bash "$FULL_WS/scripts/cleanroom_bootstrap.sh" check
    fi
    echo "[GPU full] running full official latency-2 chain (STA/final-view gate compile/1000x2 replay/Nano 12/12/power)"
    bash "$FULL_WS/scripts/reproduce_gpu_optimization.sh" official
    echo "[GPU full] full official latency-2 chain complete"
  fi
elif [ -f "$FULL_WS/work/optimization/inputs.bin" ] && [ -f "$FULL_WS/scripts/reproduce_gpu_optimization.sh" ]; then
  echo "[GPU full] full workspace detected at $FULL_WS; use --full (or --full-check) to run cleanroom bootstrap/check + official chain"
else
  echo "[GPU full] heavy workspace/final views not present (expected for a clean staged checkout); staged checks are complete; set GPU_WORKSPACE=<path> or provide GPU_FINAL_VIEW_BUNDLE/--bundle and use --full for the heavy official chain"
fi
echo "ALL GPU STAGED CHECKS PASSED (one-click GPU reproduction)."
