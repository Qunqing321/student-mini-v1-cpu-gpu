#!/usr/bin/env python3
"""Verify the routed 10x10 gate-netlist 1000-record UART replay and emit per-case records.

Default inputs (written by the background replay/watcher):
  fullsoc/routed10_trace_1000.log
  fullsoc/routed10_replay_summary.json (from watcher)
This script is read-only against the running replay; run it after completion.
"""
import argparse, hashlib, json, re, math
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
BUILD = Path("/mnt/d/student-mini-v1-cpu-gpu-build")
REC = re.compile(r"^STUDENT_CPU ordinal=(\d+) status=(\d+) cycles=0:(\d+) instructions=0:(\d+) "
                 r"ibus_bytes=0:(\d+) dbus_bytes=0:(\d+) dma_bytes=0:(\d+) primitive=(-?\d+) "
                 r"bits=([0-9a-f,]*) selected=([0-9,]*)", re.M)
TOK = re.compile(r"^STUDENT_NATIVE_TOKEN step=(\d+) token=(\d+)", re.M)
STATUS = {"OK": 0, "BAD_DESCRIPTOR": 1, "BAD_LENGTH": 2, "NUMERIC_ERROR": 4, "BUS_ERROR": 5}

def sha(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--console", type=Path, default=HERE / "fullsoc/routed10_trace_1000.log")
    ap.add_argument("--summary", type=Path, default=HERE / "fullsoc/routed10_replay_summary.json")
    ap.add_argument("--records", type=Path, default=REPO / "data/records/cpu.jsonl")
    ap.add_argument("--sessions", type=Path, default=REPO / "data/nano/sessions.json")
    ap.add_argument("--out-jsonl", type=Path, default=HERE / "cpu_records_routed_candidate.jsonl")
    ap.add_argument("--out-summary", type=Path, default=HERE / "fullsoc/routed10_verified_summary.json")
    args = ap.parse_args()
    text = args.console.read_text(encoding="utf-8", errors="replace")
    rows = {}
    for m in REC.finditer(text):
        o = int(m.group(1))
        rows[o] = {
            "status": int(m.group(2)), "cycles": int(m.group(3)), "instructions": int(m.group(4)),
            "ibus_bytes": int(m.group(5)), "dbus_bytes": int(m.group(6)), "dma_bytes": int(m.group(7)),
            "primitive": int(m.group(8)),
            "bits": [int(x, 16) for x in m.group(9).split(",") if x],
            "selected": [int(x) for x in m.group(10).split(",") if x],
        }
    toks = [int(m.group(2)) for m in TOK.finditer(text)]
    base = [json.loads(l) for l in args.records.read_text(encoding="utf-8").splitlines() if l.strip()]
    sessions = json.loads(args.sessions.read_text(encoding="utf-8"))
    # Weather session is index 6 in data/nano/sessions.json
    expected_tokens = sessions["cpu"]["sessions"][6]["tokens"]
    complete = "STUDENT_CPU_COMPLETE count=1000" in text
    native_complete = "STUDENT_NATIVE_CPU_COMPLETE " in text
    mismatches = []
    out_rows = []
    for b in base:
        o = b["ordinal"]; obs = b["observation"]; got = rows.get(o)
        if got is None:
            mismatches.append({"ordinal": o, "reason": "missing"}); continue
        exp_status = STATUS.get(obs.get("actual_status"), -1)
        exp_bits = obs.get("actual_bits", [])
        exp_sel = obs.get("actual_selected", obs.get("selected", []))
        exp_prim = obs.get("primitive", 0)
        ok = (got["status"] == exp_status and got["bits"] == exp_bits and
              got["selected"] == exp_sel and got["primitive"] == exp_prim)
        if not ok:
            mismatches.append({"ordinal": o, "reason": "payload"})
        ratio = obs["cycles"] / got["cycles"] if got["cycles"] else None
        out_rows.append({
            "platform": "cpu", "ordinal": o, "case": b["case"], "seed": b["seed"],
            "input_sha256": b["input_sha256"], "baseline_cycles": obs["cycles"],
            "candidate_routed_cycles": got["cycles"], "speedup_cycles": round(ratio, 8) if ratio else None,
            "baseline_observation": {k: obs[k] for k in ("actual_status", "primitive", "actual_bits", "selected", "cycles", "instructions", "ibus_bytes", "dbus_bytes", "dma_bytes") if k in obs},
            "candidate_routed_observation": got, "payload_match": ok,
            "status": "PASS" if ok else "FAIL", "backend": "routed-gate-verilator",
            "netlist": "boundary-10/6_final.v",
        })
    args.out_jsonl.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out_rows), encoding="utf-8")
    status = "PASS" if (len(rows) == 1000 and complete and native_complete and not mismatches and toks == expected_tokens) else "FAIL"
    summary = {
        "schema_version": 1, "kind": "candidate-nano-sw-routed10-1000-record-uart-check",
        "status": status, "is_routed_gate": True,
        "console": str(args.console), "console_sha256": sha(args.console),
        "netlist": "boundary-10/6_final.v",
        "netlist_sha256": "c551967d4158a99c0e8bc4f5f1196a748f11b0f4a41313050b5166772fbb3966",
        "records_seen": len(rows), "record_mismatches": len(mismatches),
        "mismatch_examples": mismatches[:20], "cpu_complete": complete,
        "native_complete": native_complete, "nano_expected": expected_tokens,
        "nano_actual": toks, "nano_match": toks == expected_tokens,
        "per_case_records": str(args.out_jsonl),
        "note": "Cycle-accurate routed gate-netlist replay on boundary-10/6_final.v with functional sky130 cell models; final physical signoff (hold/antenna/PSM/6_final.sdc) remains separately tracked.",
    }
    if args.summary.is_file():
        try:
            old = json.loads(args.summary.read_text(encoding="utf-8"))
            summary["watcher_summary"] = old
        except Exception:
            pass
    args.out_summary.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("status", "records_seen", "record_mismatches", "cpu_complete", "native_complete", "nano_match", "console_sha256")}, indent=2))
    return 0 if status == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
