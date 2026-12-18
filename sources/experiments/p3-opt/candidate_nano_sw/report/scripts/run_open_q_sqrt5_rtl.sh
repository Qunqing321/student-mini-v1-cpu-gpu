#!/usr/bin/env bash
# Reproduce the A3 sqrt5 open-question v2 RTL console without touching nano12/.
# Requires the built v2 RTL boundary-replay binary and v2 sim_rom from the
# external build/workspace; paths can be overridden with environment variables.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="${REPO_ROOT:-$(cd "$HERE/../../../../../.." && pwd)}"
PY="${PYTHON:-python3}"
command -v "$PY" >/dev/null 2>&1 || PY=python
BUILD_ROOT="${BUILD_ROOT:-/mnt/d/student-mini-v1-cpu-gpu-build}"
ASSETS="$REPO_ROOT/sources/experiments/p3-opt/candidate_nano_sw/report/repro_assets"
BIN="${VCPU_BOUNDARY_REPLAY:-/mnt/e/sram_uarthack/rtl_v2/obj/Vcpu_boundary_replay}"
SIM_ROM="${V2_SIM_ROM:-/mnt/e/sram_uarthack/rtl_v2/sim_rom.init}"
Q06_DIR="${Q06_DIR:-$BUILD_ROOT/nanosw-nano12/q06}"
SQRT8_GATEWARE="${SQRT8_GATEWARE:-$BUILD_ROOT/sqrt8-bios/soc/gateware}"
INPUTS="${SQRT5_RTL_INPUTS:-$BUILD_ROOT/sqrt5-rtl-inputs}"
WORK="${SQRT5_RTL_WORK:-${TMPDIR:-/tmp}/sqrt5-rtl-run}"
USE_PACKAGED=0
if [ ! -x "$BIN" ] && [ -x "$ASSETS/vcpu_boundary_replay" ]; then BIN="$ASSETS/vcpu_boundary_replay"; USE_PACKAGED=1; fi
if [ ! -e "$SIM_ROM" ] && [ -e "$ASSETS/sim_rom.init" ]; then SIM_ROM="$ASSETS/sim_rom.init"; USE_PACKAGED=1; fi
if [ ! -e "$Q06_DIR/sim_mem_3.init" ] && [ -e "$ASSETS/q06_sim_mem.tar.gz" ]; then
  INPUTS="${SQRT5_RTL_INPUTS:-${TMPDIR:-/tmp}/sqrt5-rtl-inputs}"
  rm -rf "$INPUTS"; mkdir -p "$INPUTS"
  "$PY" - "$ASSETS/q06_sim_mem.tar.gz" "$ASSETS/sqrt5_sim_mem_3.init.gz" "$INPUTS" <<'PY'
import gzip, os, sys, tarfile
with tarfile.open(sys.argv[1], 'r:gz') as tf:
    tf.extractall(sys.argv[3], filter='data')
open(os.path.join(sys.argv[3], 'sim_mem_3.init'), 'wb').write(gzip.open(sys.argv[2], 'rb').read())
PY
  USE_PACKAGED=1
fi

for p in "$BIN" "$SIM_ROM" "$INPUTS/sim_mem_3.init"; do
  if [ ! -e "$p" ]; then
    echo "missing required artifact: $p" >&2
    echo "set VCPU_BOUNDARY_REPLAY/V2_SIM_ROM/BUILD_ROOT or use packaged report/repro_assets" >&2
    exit 2
  fi
done

if [ "$USE_PACKAGED" = "1" ]; then
  echo "[1/3] using packaged pinned sqrt5 replay assets"
else
  echo "[1/3] prepare isolated sqrt5 SDRAM init"
  "$PY" "$HERE/prepare_sqrt5_rtl_inputs.py" --q06-dir "$Q06_DIR" --sqrt8-gateware "$SQRT8_GATEWARE" --output "$INPUTS"
fi

echo "[2/3] run v2 RTL boundary replay in isolated work dir"
rm -rf "$WORK"
mkdir -p "$WORK"
for n in sim_mem.init sim_mem_1.init sim_mem_2.init sim_mem_3.init sim_mem_4.init sim_sram.init; do
  ln -s "$INPUTS/$n" "$WORK/$n"
done
ln -s "$SIM_ROM" "$WORK/sim_rom.init"
(
  cd "$WORK"
  timeout 1200 "$BIN" > console.log 2> run.log
  echo "EXIT=$?" > exit.txt
)

echo "[3/3] check tokens and records"
"$PY" - "$WORK/console.log" <<'PY'
import re, sys
s = open(sys.argv[1], encoding='utf-8', errors='replace').read()
lines = s.splitlines()
tokens = [t for _, t in sorted((int(m.group(1)), int(m.group(2))) for l in lines for m in [re.search(r'STUDENT_NATIVE_TOKEN step=(\d+) token=(\d+)', l)] if m)]
expected = [67,69,84,97,90,56,71,51,82,8,4]
records = sum(1 for l in lines if l.startswith('STUDENT_CPU ordinal='))
complete = any(l.startswith('STUDENT_NATIVE_CPU_COMPLETE') for l in lines)
print('cpu_records', records, 'tokens', tokens, 'complete', complete)
if records != 1000 or tokens != expected or not complete:
    raise SystemExit('sqrt5 RTL replay validation FAILED')
print('PASS: sqrt5 RTL console matches expected weather-template tokens (A3.2 remains 0/1)')
PY
echo "console: $WORK/console.log"
if [ "${UPDATE_PACKAGE:-0}" = "1" ]; then
  cp "$WORK/console.log" "$REPO_ROOT/sources/experiments/p3-opt/candidate_nano_sw/report/logs/open_q_sqrt5_v2_rtl_console.log"
  echo "updated packaged log; refresh evidence_index.json/measurement hashes if needed"
fi
