#!/usr/bin/env python3
"""Extract baseline routed per-case gate records from preserved live-SDRAM log.

Read-only against build dir; writes candidate repo A2 baseline-routed JSONL/summary.
"""
import json, re, hashlib
from pathlib import Path
REPO = Path(__file__).resolve().parents[6]
CAND = REPO / "sources/experiments/p3-opt/candidate_nano_sw"
LOG = Path("/mnt/d/student-mini-v1-cpu-gpu-build/baseline-gatesim/baseline-timing-live-sdram-ext/run.log")
if not LOG.exists():
    LOG = Path(r"D:/student-mini-v1-cpu-gpu-build/baseline-gatesim/baseline-timing-live-sdram-ext/run.log")
BASE = REPO / "data/records/cpu.jsonl"
OUT = CAND / "cpu_records_baseline_routed.jsonl"
SUM = CAND / "cpu_records_baseline_routed_summary.json"
rec_re = re.compile(r"^STUDENT_CPU ordinal=(\d+) status=(\d+) cycles=0:(\d+) instructions=0:(\d+) "
                    r"ibus_bytes=0:(\d+) dbus_bytes=0:(\d+) dma_bytes=0:(\d+) primitive=(-?\d+) "
                    r"bits=([0-9a-f,]*) selected=([0-9,]*)", re.M)

def main():
    body = []
    for line in LOG.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^TIMING\s+\d+\s+UART\s?(.*)$", line)
        if m:
            body.append(m.group(1))
        elif line.startswith("STUDENT_CPU ") or line.startswith("STUDENT_NATIVE_"):
            body.append(line)
    text = "\n".join(body)
    got = {}
    for m in rec_re.finditer(text):
        o = int(m.group(1))
        got[o] = {"status": int(m.group(2)), "cycles": int(m.group(3)), "instructions": int(m.group(4)),
                  "ibus_bytes": int(m.group(5)), "dbus_bytes": int(m.group(6)), "dma_bytes": int(m.group(7)),
                  "primitive": int(m.group(8)), "bits": [int(x, 16) for x in m.group(9).split(",") if x],
                  "selected": [int(x) for x in m.group(10).split(",") if x]}
    tokens = [int(x) for x in re.findall(r"STUDENT_NATIVE_TOKEN step=\d+ token=(\d+)", text)]
    baseline = [json.loads(l) for l in BASE.read_text(encoding="utf-8").splitlines() if l.strip()]
    rows = []
    mismatches = []
    for b in baseline:
        o = b["ordinal"]
        obs = b["observation"]
        g = got.get(o)
        exp = {"status": {"OK": 0, "BAD_DESCRIPTOR": 1, "BAD_LENGTH": 2, "NUMERIC_ERROR": 4, "BUS_ERROR": 5}.get(obs["actual_status"], -1),
               "bits": obs["actual_bits"], "selected": obs.get("actual_selected", obs.get("selected", [])),
               "primitive": obs.get("primitive", 0)}
        ok = g is not None and g["status"] == exp["status"] and g["bits"] == exp["bits"] and g["selected"] == exp["selected"] and g["primitive"] == exp["primitive"]
        if not ok:
            mismatches.append({"ordinal": o, "expected": exp, "actual": g})
        rows.append({"platform": "cpu", "ordinal": o, "case": b["case"], "seed": b["seed"],
                     "input_sha256": b["input_sha256"], "routed_gate_observation": g,
                     "payload_match_vs_golden": ok, "status": "PASS" if ok else "FAIL",
                     "backend": "delivered routed baseline top + 25 delivered routed ROM banks (live SDRAM model)",
                     "source_log": str(LOG)})
    expected = [67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]
    complete = len(got) == 1000 and "STUDENT_CPU_COMPLETE count=1000" in text and "STUDENT_NATIVE_CPU_COMPLETE " in text
    summary = {
        "schema_version": 1, "kind": "baseline-cpu-routed-per-case-records",
        "status": "PASS" if complete and not mismatches and tokens == expected else "FAIL",
        "source_log": str(LOG), "source_log_sha256": hashlib.sha256(LOG.read_bytes()).hexdigest(),
        "records": len(got), "expected_records": 1000, "record_mismatches": len(mismatches),
        "mismatch_examples": mismatches[:5], "tokens": tokens, "nano_expected": expected,
        "cpu_complete": "STUDENT_CPU_COMPLETE count=1000" in text,
        "native_complete": "STUDENT_NATIVE_CPU_COMPLETE " in text,
        "provenance": "physical/cpu/top/6_final.v.gz SHA 61fae782... + 25 delivered routed banks; validated live SDRAM model; see candidate/qa_response_results.json baseline section",
        "note": "Baseline-routed place of A2; extracted from preserved baseline-timing-live-sdram-ext/run.log.",
    }
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    SUM.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("status", "records", "record_mismatches", "tokens", "cpu_complete", "native_complete")}, indent=2))

if __name__ == "__main__":
    main()
