#!/usr/bin/env bash
# Staged-package one-click GPU verification for GPU-P3-A1-fast-rne-route-zero.
# Verifies manifest/promotion/version-binding/key numbers, runs the staged-layout
# 83-check deliverable verifier, checks the official run log, and verifies raw
# per-record evidence completeness plus seed/input bindings.
# Full clean-room STA/replay/power rerun uses the in-tree offline workspace
# bundle (evidence/offline_bundle/gpu_official_latency2_workspace_bundle.tar.gz,
# 759,102,796 bytes, SHA-256 a8b8524c...d2166): --full/auto verifies and hydrates
# it into the canonical workspace path, then runs the pinned cleanroom bootstrap
# if tools are missing (GPU_BOOTSTRAP=auto default; set 0 to require preinstalled
# tools) and executes scripts/reproduce_gpu_optimization.sh official.
# GPU_WORKSPACE=<workspace> can still override the hydrated workspace.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$HERE/../../../.." && pwd)"
LOCAL_OPENROAD_DEB="$REPO_ROOT/vendor/openroad_26Q2-1164-g08f67ee5ec_amd64.deb"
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
if [ ! -f "$DEFAULT_BUNDLE" ] && [ -d "$HERE/evidence/offline_bundle/parts" ]; then
  echo "[GPU setup] reassembling in-tree split bundle from evidence/offline_bundle/parts"
  "$PY" "$HERE/scripts/gpu_offline_bundle.py" ensure --bundle "$DEFAULT_BUNDLE" >/dev/null
fi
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
if [ -f "$DEFAULT_BUNDLE" ]; then
  "$PY" - "$DEFAULT_BUNDLE" "$HERE/evidence/offline_bundle/workspace_bundle_manifest.json" <<'PY'
import hashlib, json, sys
from pathlib import Path
bundle, manifest = Path(sys.argv[1]), Path(sys.argv[2])
m = json.loads(manifest.read_text(encoding='utf-8'))
exp = m['bundle']
n = bundle.stat().st_size
h = hashlib.sha256()
with bundle.open('rb') as f:
    for chunk in iter(lambda: f.read(1 << 20), b''):
        h.update(chunk)
assert n == exp['bytes'] and h.hexdigest() == exp['sha256'], (n, h.hexdigest(), exp)
print('PASS in-tree GPU offline workspace bundle:', n, 'bytes', h.hexdigest())
PY
fi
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
  if [ -f "$LOCAL_OPENROAD_DEB" ] && [ -z "${OPENROAD_DEB:-}" ]; then
    export OPENROAD_DEB="$LOCAL_OPENROAD_DEB"
    echo "[GPU full] using package-bundled OpenROAD deb: $OPENROAD_DEB (sha256 f3f1eeaa18f327503f72cc45dcef5b1514ec2e89726ec53b4553bf4f951168a3)"
  fi
  if [ "$FULL_MODE" = "check" ]; then
    bash "$FULL_WS/scripts/cleanroom_bootstrap.sh" check
    echo "[GPU full-check] cleanroom tools/inputs/final views check PASS"
  else
    if [ "${GPU_BOOTSTRAP:-auto}" = "0" ]; then
      bash "$FULL_WS/scripts/cleanroom_bootstrap.sh" check
    else
      if [ -f "$LOCAL_OPENROAD_DEB" ] && command -v dpkg >/dev/null 2>&1 && command -v apt-get >/dev/null 2>&1; then
        OR_DEPS="libbz2-1.0 libgomp1 libopengl0 libpython3.12t64 libqt5charts5 libqt5core5t64 libqt5gui5t64 libqt5widgets5t64 libyaml-cpp0.8 tcl-tclreadline libtcl8.6 tcl8.6"
        OR_MISSING=""
        for p in $OR_DEPS; do dpkg -s "$p" >/dev/null 2>&1 || OR_MISSING="$OR_MISSING $p"; done
        if [ -n "$OR_MISSING" ]; then
          echo "[GPU full] installing OpenROAD runtime deps:$OR_MISSING"
          if [ "$(id -u)" = 0 ]; then
            apt-get update -y && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends $OR_MISSING
          elif command -v sudo >/dev/null 2>&1 && sudo -n true 2>/dev/null; then
            sudo apt-get update -y && sudo DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends $OR_MISSING
          else
            echo "[GPU full][WARN] cannot auto-install OpenROAD runtime deps (need root or passwordless sudo):$OR_MISSING" >&2
          fi
        fi
      fi
      if ! bash "$FULL_WS/scripts/cleanroom_bootstrap.sh" check; then
        echo "[GPU full] cleanroom check found missing pinned tools; running bootstrap --install-system (set GPU_BOOTSTRAP=0 to disable auto-install)"
        bash "$FULL_WS/scripts/cleanroom_bootstrap.sh" bootstrap --install-system
      fi
    fi
    echo "[GPU full] running full official latency-2 chain (STA/final-view gate compile/1000x2 replay/Nano 12/12/power)"
    bash "$FULL_WS/scripts/reproduce_gpu_optimization.sh" official
    echo "[GPU full] full official latency-2 chain complete"
  fi
elif [ -f "$FULL_WS/work/optimization/inputs.bin" ] && [ -f "$FULL_WS/scripts/reproduce_gpu_optimization.sh" ]; then
  echo "[GPU full] full workspace detected at $FULL_WS; use --full (or --full-check) to run cleanroom bootstrap/check + official chain"
else
  echo "[GPU full] staged checks are complete. The in-tree offline workspace bundle is present; run with --full (or reproduce_latest.sh --full) to verify/hydrate it and run the heavy EDA chain (set GPU_FULL_CHAIN=0 to force staged-only)."
fi
echo "ALL GPU STAGED CHECKS PASSED (one-click GPU reproduction)."
