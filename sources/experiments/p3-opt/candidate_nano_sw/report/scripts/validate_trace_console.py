#!/usr/bin/env python3
"""Validate a cycle-trace replay console against golden 1000 CPU records and Nano tokens."""
import argparse
import hashlib
import json
import re
from pathlib import Path

REPO = Path(r"D:/student-mini-v1-cpu-gpu")
REC = re.compile(r"STUDENT_CPU ordinal=(\d+) status=(\d+) cycles=0:(\d+) instructions=0:(\d+) "
                 r"ibus_bytes=0:(\d+) dbus_bytes=0:(\d+) dma_bytes=0:(\d+) primitive=(-?\d+) "
                 r"bits=([0-9a-f,]*) selected=([0-9,]*)")
TOK = re.compile(r"STUDENT_NATIVE_TOKEN step=(\d+) token=(\d+)")
STATUS = {"OK": 0, "BAD_DESCRIPTOR": 1, "BAD_LENGTH": 2, "NUMERIC_ERROR": 4, "BUS_ERROR": 5}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("console", type=Path)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    records = [json.loads(l) for l in (REPO / "data/records/cpu.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    expected = {r["ordinal"]: r for r in records}
    got = {}
    tokens = []
    cpu_complete = False
    native_complete = False
    for line in args.console.read_text(encoding="utf-8", errors="replace").splitlines():
        m = REC.search(line)
        if m:
            g = m.groups()
            got[int(g[0])] = {"status": int(g[1]), "cycles": int(g[2]), "instructions": int(g[3]),
                              "ibus_bytes": int(g[4]), "dbus_bytes": int(g[5]), "dma_bytes": int(g[6]),
                              "primitive": int(g[7]), "bits": [int(x, 16) for x in g[8].split(",") if x],
                              "selected": [int(x) for x in g[9].split(",") if x]}
        tm = TOK.search(line)
        if tm:
            tokens.append(int(tm.group(2)))
        if line.strip() == "STUDENT_CPU_COMPLETE count=1000":
            cpu_complete = True
        if line.startswith("STUDENT_NATIVE_CPU_COMPLETE ") or line.startswith("STUDENT_NATIVE_CPU status=0 count=11"):
            native_complete = True
    mismatches = []
    for ordinal, rec in expected.items():
        g = got.get(ordinal)
        if g is None:
            continue
        obs = rec["observation"]
        exp_bits = obs.get("actual_bits") or []
        sel = obs.get("actual_selected") if "actual_selected" in obs else obs.get("selected")
        sel = sel or []
        if g["status"] != STATUS.get(obs.get("actual_status"), -1) or g["bits"] != exp_bits or g["selected"] != sel:
            mismatches.append({"ordinal": ordinal, "got_status": g["status"], "exp_status": obs.get("actual_status")})
    nano = json.loads((REPO / "data/nano/sessions.json").read_text(encoding="utf-8"))["cpu"]["sessions"][6]["tokens"]
    complete = len(got) == 1000 and cpu_complete and native_complete and tokens == nano and not mismatches
    out = {
        "console": str(args.console),
        "console_sha256": hashlib.sha256(args.console.read_bytes()).hexdigest(),
        "records_seen": len(got),
        "records_expected": 1000,
        "record_mismatches": len(mismatches),
        "mismatch_examples": mismatches[:20],
        "cpu_complete": cpu_complete,
        "native_complete": native_complete,
        "nano_tokens": tokens,
        "nano_expected": nano,
        "nano_match": tokens == nano,
        "status": "PASS" if complete else ("IN_PROGRESS" if len(mismatches) == 0 else "FAIL"),
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))
    if args.out:
        args.out.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
