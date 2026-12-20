#!/usr/bin/env bash
# Routed-gate replay of the CPU A3 sqrt5 open question on the v2final top +
# 25 routed ROM banks (Verilator netlist harness).
#
# Modes:
#   run_open_q_sqrt5_routed.sh                 # run full replay, verify and update packaged evidence
#   run_open_q_sqrt5_routed.sh --prepare-only  # only prepare/verify sqrt5 SDRAM inputs
#   run_open_q_sqrt5_routed.sh --finalize-only # verify an existing console in WORK and write evidence
#   run_open_q_sqrt5_routed.sh --smoke         # run only SMOKE_CYCLES (default 100000) to validate startup
# Env overrides:
#   V2FINAL_ROUTED_HARNESS=<path>   default report/scripts/cpu_physical_rebuild/harness/Vcpu_boundary_replay
#   SQRT5_ROUTED_WORK=<dir>         default report/logs/sqrt5_routed_v2final
#   MAX_CYCLES=300000000            harness cycle cap (full replay is ~150M cycles, several hours on 1 core)
#   SMOKE_CYCLES=100000
#   UPDATE_PACKAGE=1                copy console + summary into packaged evidence (default 1 on full/finalize)
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPORT_ROOT="$(cd "$HERE/.." && pwd)"
CAND="$(cd "$REPORT_ROOT/.." && pwd)"
REPO_ROOT="$(cd "$CAND/../../../.." && pwd)"
PY="${PYTHON:-python3}"
command -v "$PY" >/dev/null 2>&1 || PY=python3
ASSETS="$REPORT_ROOT/repro_assets"
HARNESS="${V2FINAL_ROUTED_HARNESS:-$HERE/cpu_physical_rebuild/harness/Vcpu_boundary_replay}"
WORK="${SQRT5_ROUTED_WORK:-$REPORT_ROOT/logs/sqrt5_routed_v2final}"
MODE="${1:-run}"
MAX_CYCLES="${MAX_CYCLES:-300000000}"
SMOKE_CYCLES="${SMOKE_CYCLES:-100000}"
UPDATE_PACKAGE="${UPDATE_PACKAGE:-1}"
if [ "$MODE" = "--prepare-only" ]; then RUN=0; FINALIZE=0; SMOKE=0; UPDATE_PACKAGE=0;
elif [ "$MODE" = "--finalize-only" ]; then RUN=0; FINALIZE=1; SMOKE=0;
elif [ "$MODE" = "--smoke" ]; then RUN=1; FINALIZE=0; SMOKE=1; UPDATE_PACKAGE=0; MAX_CYCLES="$SMOKE_CYCLES";
elif [ "$MODE" = "run" ] || [ "$MODE" = "--run" ]; then RUN=1; FINALIZE=1; SMOKE=0;
else echo "usage: $0 [run|--prepare-only|--finalize-only|--smoke]" >&2; exit 2; fi

mkdir -p "$WORK/inputs"
if [ "$RUN" = "1" ] || [ "$MODE" = "--prepare-only" ]; then
  echo "[1/4] prepare sqrt5 SDRAM init from packaged q06 + sqrt5 bank3 override"
  "$PY" - "$ASSETS/q06_sim_mem.tar.gz" "$ASSETS/sqrt5_sim_mem_3.init.gz" "$WORK/inputs" <<'PY'
import gzip, hashlib, os, sys, tarfile
from pathlib import Path
tar_path, override, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
with tarfile.open(tar_path, 'r:gz') as tf:
    tf.extractall(out, filter='data')
(out / 'sim_mem_3.init').write_bytes(gzip.open(override, 'rb').read())
expected = {
 'sim_mem.init': None, 'sim_mem_1.init': None, 'sim_mem_2.init': None,
 'sim_mem_4.init': None, 'sim_sram.init': None, 'sim_mem_3.init': '31b31b9e8dd03ab134d0d034c16fd1c19b0a00bb7525cc54f2efd64bab3f74b8',
}
for name in expected:
    p = out / name
    assert p.is_file(), p
    if expected[name]:
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        assert h == expected[name], (name, h)
print('PASS sqrt5 SDRAM init prepared:', out)
PY
  # ensure sim_rom.init for harness/SDRAM model compatibility (root files)
  cp "$ASSETS/sim_rom.init" "$WORK/inputs/sim_rom.init"
else
  echo "[1/4] reuse prepared inputs in $WORK/inputs"
fi
if [ "$MODE" = "--prepare-only" ]; then echo "PREPARE_ONLY_DONE: $WORK/inputs"; exit 0; fi
if [ ! -x "$HARNESS" ]; then
  echo "missing executable routed harness: $HARNESS" >&2
  echo "provide V2FINAL_ROUTED_HARNESS or build it with report/scripts/cpu_physical_rebuild/build_v2final_routed_harness.sh" >&2
  exit 3
fi
if [ "$RUN" = "1" ]; then
  echo "[2/4] run v2final routed gate replay (max_cycles=$MAX_CYCLES; full run ~150M cycles, several hours on 1 core)"
  rm -f "$WORK/console.log" "$WORK/stdout.log" "$WORK/progress.log" "$WORK/exit.txt"
  (
    cd "$WORK"
    SIM_CONSOLE_OUT="$WORK/console.log" "$HARNESS" "$MAX_CYCLES" "$WORK/inputs" > "$WORK/stdout.log" 2> "$WORK/progress.log"
    echo $? > "$WORK/exit.txt"
  )
  cat "$WORK/stdout.log"
  echo "exit=$(cat "$WORK/exit.txt") console_bytes=$(stat -c %s "$WORK/console.log" 2>/dev/null || echo 0)"
else
  echo "[2/4] reuse existing console $WORK/console.log"
fi
if [ "$SMOKE" = "1" ]; then
  echo "[3/4] smoke mode: checking harness started, consumed inputs and exited at requested cycle cap"
  test -s "$WORK/console.log" || { echo "no console output"; exit 1; }
  grep -q "cycles=$MAX_CYCLES " "$WORK/stdout.log" || { echo "harness did not reach cycle cap $MAX_CYCLES"; cat "$WORK/stdout.log"; exit 1; }
  test "$(cat "$WORK/exit.txt")" = "0" || { echo "harness non-zero exit"; exit 1; }
  cat "$WORK/stdout.log"
  echo "SMOKE_PASS (startup/input binding only; not a functional/complete replay)"
  exit 0
fi
echo "[3/4] verify routed sqrt5 console against RTL console and golden records"
"$PY" "$HERE/verify_sqrt5_routed.py" \
  --routed-console "$WORK/console.log" \
  --rtl-console "$REPORT_ROOT/logs/open_q_sqrt5_v2_rtl_console.log" \
  --stdout "$WORK/stdout.log" \
  --exit-file "$WORK/exit.txt" \
  --harness "$HARNESS" \
  --inputs-dir "$WORK/inputs" \
  --out-json "$WORK/a3_sqrt5_open_question_routed.json"
if [ "$FINALIZE" = "1" ] && [ "$UPDATE_PACKAGE" = "1" ]; then
  echo "[4/4] update packaged evidence copies"
  cp "$WORK/console.log" "$CAND/fullsoc/sqrt5_routed_v2final_console.log"
  cp "$WORK/stdout.log" "$CAND/fullsoc/sqrt5_routed_v2final_stdout.log"
  cp "$WORK/a3_sqrt5_open_question_routed.json" "$REPORT_ROOT/measurements/a3_sqrt5_open_question_routed.json"
  cp "$WORK/a3_sqrt5_open_question_routed.json" "$CAND/fullsoc/nanosw10_uarthack_sqrt5_routed_summary.json"
  echo "updated packaged routed sqrt5 evidence; refresh evidence_index/version_binding hashes if needed"
else
  echo "[4/4] evidence refresh skipped (UPDATE_PACKAGE=0 or --finalize-only with explicit work dir)"
fi
echo "PASS: sqrt5 routed-gate replay tokens match RTL (note A3.2 scoring remains 0/1 because the answer is the weather template)"
