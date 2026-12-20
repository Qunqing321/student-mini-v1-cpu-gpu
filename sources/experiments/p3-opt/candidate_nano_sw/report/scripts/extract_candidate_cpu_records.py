#!/usr/bin/env python3
"""Extract candidate RTL per-record CPU observations from a saved console.

Input console default: candidate_nano_sw/nano12/q00-console.log (candidate RTL).
Outputs:
  candidate_nano_sw/cpu_records_candidate.jsonl
  candidate_nano_sw/cpu_records_candidate_summary.json
  candidate_nano_sw/report/measurements/d1_cpu_per_case_summary.json
"""
import json, re, math, hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[6]
CAND = REPO / "sources/experiments/p3-opt/candidate_nano_sw"
BASE = REPO / "data/records/cpu.jsonl"
CONSOLE = CAND / "nano12/q00-console.log"
OUT_JSONL = CAND / "cpu_records_candidate.jsonl"
OUT_SUM = CAND / "cpu_records_candidate_summary.json"
OUT_D1 = CAND / "report/measurements/d1_cpu_per_case_summary.json"

rec_re = re.compile(r"^STUDENT_CPU ordinal=(\d+) status=(\d+) cycles=0:(\d+) instructions=0:(\d+) "
                    r"ibus_bytes=0:(\d+) dbus_bytes=0:(\d+) dma_bytes=0:(\d+) primitive=(-?\d+) "
                    r"bits=([0-9a-f,]*) selected=([0-9,]*)", re.M)

def parse_console(text):
    rows = {}
    for m in rec_re.finditer(text):
        o = int(m.group(1))
        rows[o] = {
            "status": int(m.group(2)),
            "cycles": int(m.group(3)),
            "instructions": int(m.group(4)),
            "ibus_bytes": int(m.group(5)),
            "dbus_bytes": int(m.group(6)),
            "dma_bytes": int(m.group(7)),
            "primitive": int(m.group(8)),
            "bits": [int(x, 16) for x in m.group(9).split(",") if x],
            "selected": [int(x) for x in m.group(10).split(",") if x],
        }
    return rows

def main():
    baseline = [json.loads(l) for l in BASE.read_text(encoding="utf-8").splitlines() if l.strip()]
    text = CONSOLE.read_text(encoding="utf-8", errors="replace")
    cand = parse_console(text)
    assert len(cand) == 1000, len(cand)
    out_rows = []
    mismatches = []
    ratios = []
    by_op = {}
    for b in baseline:
        o = b["ordinal"]
        obs = b["observation"]
        c = cand[o]
        exp = {
            "status": {"OK": 0, "BAD_DESCRIPTOR": 1, "BAD_LENGTH": 2, "NUMERIC_ERROR": 4, "BUS_ERROR": 5}.get(obs["actual_status"], -1),
            "bits": obs["actual_bits"],
            "selected": obs.get("actual_selected", obs.get("selected", [])),
            "primitive": obs.get("primitive", 0),
        }
        got = {"status": c["status"], "bits": c["bits"], "selected": c["selected"], "primitive": c["primitive"]}
        ok = got == exp
        if not ok:
            mismatches.append({"ordinal": o, "expected": exp, "actual": got})
        ratio = obs["cycles"] / c["cycles"] if c["cycles"] else None
        if ratio:
            ratios.append(ratio)
        op = b["case"]["operator"]
        by_op.setdefault(op, {"base": [], "cand": [], "ratios": []})
        by_op[op]["base"].append(obs["cycles"])
        by_op[op]["cand"].append(c["cycles"])
        by_op[op]["ratios"].append(ratio)
        out_rows.append({
            "platform": "cpu",
            "ordinal": o,
            "case": b["case"],
            "seed": b["seed"],
            "input_sha256": b["input_sha256"],
            "baseline_cycles": obs["cycles"],
            "candidate_cycles": c["cycles"],
            "speedup_cycles": round(ratio, 8) if ratio else None,
            "baseline_observation": {k: obs[k] for k in ("actual_status", "primitive", "actual_bits", "selected", "cycles", "instructions", "ibus_bytes", "dbus_bytes", "dma_bytes") if k in obs},
            "candidate_observation": c,
            "payload_match": ok,
            "status": "PASS" if ok else "FAIL",
            "backend": "vexriscv-rtl",
            "candidate_console": "sources/experiments/p3-opt/candidate_nano_sw/nano12/q00-console.log",
        })
    OUT_JSONL.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out_rows), encoding="utf-8")
    ops = {}
    for op, v in sorted(by_op.items()):
        ops[op] = {
            "records": len(v["cand"]),
            "baseline_mean_cycles": sum(v["base"]) / len(v["base"]),
            "candidate_mean_cycles": sum(v["cand"]) / len(v["cand"]),
            "mean_ratio_of_means": (sum(v["base"]) / len(v["base"])) / (sum(v["cand"]) / len(v["cand"])),
            "geometric_mean_per_case_speedup": math.exp(sum(math.log(r) for r in v["ratios"]) / len(v["ratios"])),
        }
    geomean_ops = math.exp(sum(math.log(v["mean_ratio_of_means"]) for v in ops.values()) / len(ops))
    geomean_cases = math.exp(sum(math.log(r) for r in ratios) / len(ratios))
    summary = {
        "schema_version": 1,
        "kind": "candidate-nano-sw-cpu-rtl-per-case-records",
        "status": "PASS" if not mismatches else "FAIL",
        "source_console": str(CONSOLE),
        "source_console_sha256": hashlib.sha256(CONSOLE.read_bytes()).hexdigest(),
        "baseline_records": str(BASE),
        "records": len(out_rows),
        "record_mismatches": len(mismatches),
        "mismatch_examples": mismatches[:5],
        "operators": ops,
        "geometric_mean_operator_means_speedup": geomean_ops,
        "geometric_mean_per_case_speedup": geomean_cases,
        "geometric_gain_percent": (geomean_ops - 1) * 100,
        "note": "Candidate RTL per-record data extracted from q00-console.log; cycles are from the VexRiscv RTL replay. Routed-netlist per-case results and pre-optimization routed-netlist per-case results are still missing; this file fills only the candidate RTL side of A2/D.1.",
        "evidence": {
            "jsonl": "cpu_records_candidate.jsonl",
            "console": "nano12/q00-console.log",
        },
    }
    OUT_SUM.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    OUT_D1.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("status", "records", "record_mismatches", "operators",
                                               "geometric_mean_operator_means_speedup",
                                               "geometric_mean_per_case_speedup", "geometric_gain_percent")}, indent=2))

if __name__ == "__main__":
    main()
