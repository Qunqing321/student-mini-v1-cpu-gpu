#!/bin/bash
set -u
D=/mnt/e/routed10_eco_replay
REPO=/mnt/d/student-mini-v1-cpu-gpu/sources/experiments/p3-opt/candidate_nano_sw/fullsoc
while [ ! -f "$D/run-eco-full.exit" ]; do
  sleep 60
done
cp "$D/out-eco-full/console.log" "$REPO/routed10_eco_trace_1000.log"
cp "$D/out-eco-full/mismatch.log" "$REPO/routed10_eco_trace_mismatch.log" 2>/dev/null || true
cp "$D/run-eco-full.log" "$REPO/routed10_eco_trace_run.log"
python3 - <<'PY'
from pathlib import Path
import json, hashlib
D = Path("/mnt/e/routed10_eco_replay")
R = Path("/mnt/d/student-mini-v1-cpu-gpu/sources/experiments/p3-opt/candidate_nano_sw/fullsoc")
log = R / "routed10_eco_trace_1000.log"
text = log.read_text(errors="ignore")
recs = sum(1 for l in text.splitlines() if l.startswith("STUDENT_CPU ordinal="))
toks = sum(1 for l in text.splitlines() if l.startswith("STUDENT_NATIVE_TOKEN"))
ops = sum(1 for l in text.splitlines() if l.startswith("STUDENT_NATIVE_OPERATOR"))
run = (D / "run-eco-full.log").read_text(errors="ignore")
mism = (D / "out-eco-full/mismatch.log").read_text(errors="ignore")
summary = {
  "status": "DONE",
  "netlist": "/mnt/e/routed10_eco_final/6_final_eco.v",
  "netlist_sha256": hashlib.sha256(Path("/mnt/e/routed10_eco_final/6_final_eco.v").read_bytes()).hexdigest(),
  "sim_cell_library": "/mnt/d/student-mini-v1-cpu-gpu-build/fullsoc-trace-routed10/sky130_clean_lib.v",
  "records": recs,
  "tokens": toks,
  "operators": ops,
  "mismatch_lines": len(mism.splitlines()),
  "run_tail": run.strip().splitlines()[-6:],
  "log_sha256": hashlib.sha256(log.read_bytes()).hexdigest(),
}
(R / "routed10_eco_replay_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
print(json.dumps(summary, indent=2))
PY
echo ROUTED10_ECO_FINALIZED
