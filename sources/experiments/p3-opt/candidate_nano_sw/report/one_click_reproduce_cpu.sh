#!/usr/bin/env bash
# One-click CPU candidate reproduction: install minimal host tools if needed,
# verify packaged evidence, rebuild/run C.1 host experiment, and replay the
# v2final CPU RTL q06 weather 1000-record + Nano session from packaged assets.
#
# Usage:
#   bash sources/experiments/p3-opt/candidate_nano_sw/report/one_click_reproduce_cpu.sh
#   bash .../one_click_reproduce_cpu.sh --with-sqrt5   # also replay A3 sqrt5 RTL log
# Environment overrides: CC (default gcc), PYTHON (default python3), SKIP_INSTALL=1.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$HERE/../../../../.." && pwd)"
CAND="$REPO_ROOT/sources/experiments/p3-opt/candidate_nano_sw"
ASSETS="$HERE/repro_assets"
WORK="${ONECLICK_WORK:-$(mktemp -d "${TMPDIR:-/tmp}/cpu-oneclick.XXXXXX")}"
WITH_SQRT5=0
[ "${1:-}" = "--with-sqrt5" ] && WITH_SQRT5=1

have_cmd() {
  if [[ "$1" == */* ]]; then [ -x "$1" ]; else command -v "$1" >/dev/null 2>&1; fi
}

install_deps() {
  if [ "${SKIP_INSTALL:-0}" = "1" ]; then return 0; fi
  if ! command -v apt-get >/dev/null 2>&1; then return 0; fi
  local sudo=""
  if [ "$(id -u)" -ne 0 ] && command -v sudo >/dev/null 2>&1; then sudo="sudo"; fi
  echo "[setup] installing minimal host tools (python3, gcc, libc6-dev, libstdc++6)"
  $sudo apt-get update -y
  $sudo apt-get install -y --no-install-recommends python3 gcc libc6-dev libstdc++6 ca-certificates
}

PY="${PYTHON:-python3}"
CC="${CC:-gcc}"
if ! have_cmd "$PY" || ! have_cmd "$CC"; then
  install_deps
fi
if ! have_cmd "$PY"; then echo "python3 is required (auto-install failed)" >&2; exit 2; fi
if ! have_cmd "$CC"; then echo "gcc is required for C.1 host experiment (auto-install failed)" >&2; exit 2; fi
echo "[setup] python=$PY gcc=$CC work=$WORK"
mkdir -p "$WORK"
cleanup() { [ "${ONECLICK_KEEP:-0}" = "1" ] || rm -rf "$WORK"; }
trap cleanup EXIT

echo "[1/5] verify packaged baseline + candidate evidence"
(cd "$REPO_ROOT" && "$PY" verify_release.py)
"$PY" "$HERE/scripts/verify_all.py"
"$PY" "$HERE/scripts/verify_candidate_numbers.py"

echo "[2/5] rebuild and run C.1 host format/config experiment"
"$PY" "$HERE/measurements/c1_experiments/run_c1_experiment.py" \
  --cc "$CC" --output "$WORK/c1_experiment_results.json" > "$WORK/c1_stdout.log"
"$PY" - "$WORK/c1_experiment_results.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1], encoding='utf-8'))
assert d['status'] == 'PASS', d['status']
assert d['baseline_validation']['output_bits_mismatch_records'] == 0
assert d['format_variants']['bf16_trunc']['records_differing_from_baseline'] == 543
assert d['format_variants']['bf16_trunc']['differing_output_values_total'] == 3248
assert d['format_variants']['bf16_half_up']['records_differing_from_baseline'] == 196
assert d['format_variants']['bf16_half_up']['differing_output_values_total'] == 592
assert d['bf16_tie_unit_tests']['matches_prediction'] is True
print('PASS C1 host experiment: baseline 1000/1000; bf16_trunc 543/3248; bf16_half_up 196/592; tie tests matched')
PY

echo "[3/5] verify pinned replay assets"
"$PY" - "$ASSETS" <<'PY'
import hashlib, json, os, sys
base = sys.argv[1]
m = json.load(open(os.path.join(base, 'ASSETS.json'), encoding='utf-8'))
for name, rec in m['assets'].items():
    p = os.path.join(base, name)
    h = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    assert h == rec['sha256'], (name, h, rec['sha256'])
print('PASS replay asset SHA-256 manifest:', len(m['assets']), 'assets')
PY

echo "[4/5] replay v2final q06 weather (1000 records + Nano) on packaged RTL assets"
RUN="$WORK/q06_run"; mkdir -p "$RUN"
"$PY" - "$ASSETS/q06_sim_mem.tar.gz" "$RUN" <<'PY'
import sys, tarfile
with tarfile.open(sys.argv[1], 'r:gz') as tf:
    tf.extractall(sys.argv[2], filter='data')
PY
cp "$ASSETS/sim_rom.init" "$RUN/sim_rom.init"
chmod +x "$ASSETS/vcpu_boundary_replay"
(
  cd "$RUN"
  timeout 1200 "$ASSETS/vcpu_boundary_replay" > console.log 2> run.log
)
"$PY" - "$RUN/console.log" "$CAND/nano12/q06-console.log" <<'PY'
import hashlib, sys
a = open(sys.argv[1], 'rb').read()
b = open(sys.argv[2], 'rb').read()
ha, hb = hashlib.sha256(a).hexdigest(), hashlib.sha256(b).hexdigest()
assert a == b, (len(a), len(b), ha, hb)
print('PASS q06 weather RTL replay byte-identical to packaged console:', len(a), 'bytes', ha)
PY

if [ "$WITH_SQRT5" = "1" ]; then
  echo "[5/5] replay A3 sqrt5 open-question RTL console"
  SRUN="$WORK/sqrt5_run"; mkdir -p "$SRUN"
  "$PY" - "$ASSETS/q06_sim_mem.tar.gz" "$ASSETS/sqrt5_sim_mem_3.init.gz" "$SRUN" <<'PY'
import gzip, os, sys, tarfile
with tarfile.open(sys.argv[1], 'r:gz') as tf:
    tf.extractall(sys.argv[3], filter='data')
open(os.path.join(sys.argv[3], 'sim_mem_3.init'), 'wb').write(gzip.open(sys.argv[2], 'rb').read())
PY
  cp "$ASSETS/sim_rom.init" "$SRUN/sim_rom.init"
  (
    cd "$SRUN"
    timeout 1200 "$ASSETS/vcpu_boundary_replay" > console.log 2> run.log
  )
  "$PY" - "$SRUN/console.log" "$HERE/logs/open_q_sqrt5_v2_rtl_console.log" <<'PY'
import sys
a = open(sys.argv[1], 'rb').read(); b = open(sys.argv[2], 'rb').read()
assert a == b, (len(a), len(b))
print('PASS sqrt5 open-question RTL replay byte-identical to packaged console:', len(a), 'bytes')
PY
else
  echo "[5/5] skipped A3 sqrt5 replay (pass --with-sqrt5 to run it too)"
fi

echo "ALL CHECKS PASSED (one-click CPU reproduction). Work dir: $WORK"
