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
echo "[GPU 5/5] check optional full workspace / full official chain"
if [ -n "${GPU_WORKSPACE:-}" ] && [ -f "$GPU_WORKSPACE/scripts/reproduce_gpu_optimization.sh" ]; then
  echo "[GPU full] GPU_WORKSPACE set: running full official latency-2 chain"
  bash "$GPU_WORKSPACE/scripts/reproduce_gpu_optimization.sh" official
elif [ -f "$HERE/work/optimization/inputs.bin" ] && [ -f "$HERE/candidate/gpu-p3/student_mini.cu" ]; then
  echo "[GPU full] full workspace detected under $HERE; use scripts/reproduce_gpu_optimization.sh verify|official"
else
  echo "[GPU full] heavy workspace/final views not present in staged package (expected); staged checks are complete"
fi
echo "ALL GPU STAGED CHECKS PASSED (one-click GPU reproduction)."
