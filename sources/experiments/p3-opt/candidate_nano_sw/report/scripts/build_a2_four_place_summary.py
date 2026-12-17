#!/usr/bin/env python3
"""Build A2 four-place per-case summary from RTL and routed gate records."""
import json, hashlib
from pathlib import Path
REPO = Path(__file__).resolve().parents[6]
CAND = REPO / "sources/experiments/p3-opt/candidate_nano_sw"
BASE_RTL = REPO / "data/records/cpu.jsonl"
CAND_RTL = CAND / "cpu_records_candidate.jsonl"
BASE_ROUTED = CAND / "cpu_records_baseline_routed.jsonl"
CAND_ROUTED = CAND / "cpu_records_candidate_routed.jsonl"
OUT = CAND / "report/measurements/a2_four_place_summary.json"

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def load_jsonl(p):
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]

def payload_from_baseline_row(r):
    o = r["observation"]
    return {"status": {"OK": 0, "BAD_DESCRIPTOR": 1, "BAD_LENGTH": 2, "NUMERIC_ERROR": 4, "BUS_ERROR": 5}.get(o["actual_status"], -1),
            "bits": o["actual_bits"], "selected": o.get("actual_selected", o.get("selected", [])),
            "primitive": o.get("primitive", 0)}

def payload_from_console_row(r):
    for key in ("observation", "routed_gate_observation", "candidate_observation"):
        if key in r and isinstance(r[key], dict):
            x = r[key]
            if "status" in x and "bits" in x:
                return {"status": x["status"], "bits": x["bits"], "selected": x.get("selected", []), "primitive": x.get("primitive", 0)}
    return {"status": r["status"], "bits": r["bits"], "selected": r.get("selected", []), "primitive": r.get("primitive", 0)}

def main():
    base_rtl = load_jsonl(BASE_RTL)
    cand_rtl = load_jsonl(CAND_RTL)
    base_routed = load_jsonl(BASE_ROUTED)
    cand_routed = load_jsonl(CAND_ROUTED) if CAND_ROUTED.exists() else []
    ref = {r["ordinal"]: payload_from_baseline_row(r) for r in base_rtl}
    checks = {}
    for name, rows in (("candidate_rtl", cand_rtl), ("baseline_routed", base_routed), ("candidate_routed", cand_routed)):
        mism = []
        seen = set()
        for r in rows:
            o = r["ordinal"]; seen.add(o)
            payload = payload_from_console_row(r)
            if o not in ref or payload != ref[o]:
                mism.append({"ordinal": o, "expected": ref.get(o), "actual": payload})
        checks[name] = {
            "records": len(rows), "unique_ordinals": len(seen),
            "expected_records": 1000, "payload_mismatches": len(mism),
            "mismatch_examples": mism[:5],
            "status": "PASS" if len(rows) == 1000 and len(seen) == 1000 and not mism else "FAIL",
        }
    complete = len(base_rtl) == 1000 and all(checks[k]["status"] == "PASS" for k in checks)
    out = {
        "schema_version": 1,
        "kind": "candidate-nano-sw-cpu-a2-four-place-summary",
        "status": "PASS" if complete else "INCOMPLETE",
        "places": {
            "baseline_rtl": {"path": "data/records/cpu.jsonl", "sha256": sha(BASE_RTL), "records": len(base_rtl),
                             "note": "delivered baseline RTL 1000 records"},
            "candidate_rtl": {"path": "sources/experiments/p3-opt/candidate_nano_sw/cpu_records_candidate.jsonl",
                              "sha256": sha(CAND_RTL), **checks["candidate_rtl"]},
            "baseline_routed": {"path": "sources/experiments/p3-opt/candidate_nano_sw/cpu_records_baseline_routed.jsonl",
                                "sha256": sha(BASE_ROUTED), **checks["baseline_routed"],
                                "source_log_sha256": "c577d669fe483a3fcc25f08420eecca8a29d2494174fdbf95527b5d8891efd93",
                                "note": "delivered routed baseline top + 25 routed banks live-SDRAM replay"},
            "candidate_routed": ({"path": "sources/experiments/p3-opt/candidate_nano_sw/cpu_records_candidate_routed.jsonl",
                                  "sha256": sha(CAND_ROUTED), **checks["candidate_routed"],
                                  "cycle_equivalence": False,
                                  "note": "canonical 10 ns nanosw routed top + 25 routed banks independent-memory replay; payload exact, raw counters latency-changed (rom read 2 cycles, DFI output 1 cycle)"}
                                 if cand_routed else {"status": "MISSING", "records": 0}),
        },
        "note": "All four places required by A2: baseline RTL, candidate RTL, baseline routed, candidate routed. Payload fields status/output bits/selected/primitive compared per ordinal against golden/baseline RTL.",
    }
    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False)[:2500])

if __name__ == "__main__":
    main()
