#!/usr/bin/env python3
"""Verify a completed candidate routed-gate 1000-record UART log against data/records/cpu.jsonl.

The gate replay is expected to be produced with:
  gatesim_timing_sdram2 <program> <saifmap> <boundary-input-trace> <out> \
      --timing-only --sdram-model <candidate-bios sim_mem dir>
so every 1000-record UART line is printed as "TIMING <cycle> UART <line>".
"""
import json, re, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[5]
LOGS = REPO / "sources/experiments/p3-opt/candidate/nano12"
PAT = re.compile(r"TIMING \\d+ UART (STUDENT_CPU ordinal=(\\d+) status=(\\d+) cycles=(\\d+):(\\d+) instructions=(\\d+):(\\d+) ibus_bytes=(\\d+):(\\d+) dbus_bytes=(\\d+):(\\d+) dma_bytes=(\\d+):(\\d+) primitive=(-?\\d+) bits=([0-9a-f,]*) selected=([0-9,]*)")
TOK = re.compile(r"TIMING \\d+ UART (STUDENT_NATIVE_TOKEN step=\\d+ token=(\\d+))")
STATUS = {"OK": 0, "BAD_DESCRIPTOR": 1, "BAD_LENGTH": 2, "NUMERIC_ERROR": 4, "BUS_ERROR": 5}
def main():
    log = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"D:/student-mini-v1-cpu-gpu-build/candidate-gate-full-check/timing-full/run.log")
    records = [json.loads(l) for l in (REPO/"data/records/cpu.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    expected = {r["ordinal"]: r for r in records}
    rows = {}
    tokens = []
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        m = PAT.match(line)
        if m:
            g = m.groups()
            rows[int(g[1])] = dict(status=int(g[2]), bits=[int(x,16) for x in g[14].split(",") if x], selected=[int(x) for x in g[15].split(",") if x])
        t = TOK.match(line)
        if t:
            tokens.append(int(t.group(2)))
    mismatches = []
    for ordinal, record in expected.items():
        got = rows.get(ordinal)
        if got is None:
            mismatches.append(dict(ordinal=ordinal, reason="missing")); continue
        obs = record["observation"]
        bits = obs.get("actual_bits") or []
        sel = obs.get("actual_selected") if "actual_selected" in obs else obs.get("selected")
        sel = sel or []
        if got["status"] != STATUS.get(obs.get("actual_status"), -1) or got["bits"] != bits or got["selected"] != sel:
            mismatches.append(dict(ordinal=ordinal, reason="data", status=got["status"], expected_status=obs.get("actual_status")))
    nano = json.loads((REPO/"data/nano/sessions.json").read_text(encoding="utf-8"))["cpu"]["sessions"][6]["tokens"]
    result = dict(schema_version=1, kind="candidate-gate-1000-record-uart-check", status="PASS" if len(rows)==1000 and not mismatches and tokens==nano else "FAIL",
                  log=str(log), records_seen=len(rows), record_mismatches=len(mismatches), mismatch_examples=mismatches[:20],
                  nano_expected=nano, nano_actual=tokens, nano_match=tokens==nano,
                  note="Gate-level UART record comparison; this is the live-SDRAM candidate routed-gate run, not the RTL replay.")
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 0 if result["status"] == "PASS" else 1
if __name__ == "__main__":
    raise SystemExit(main())
