#!/usr/bin/env python3
"""Verify the RTL boundary replay UART console (NOT a routed/mapped gate-netlist check)."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
BUILD = Path("/mnt/d/student-mini-v1-cpu-gpu-build")
STATUS = {"OK": 0, "BAD_DESCRIPTOR": 1, "BAD_LENGTH": 2, "NUMERIC_ERROR": 4, "BUS_ERROR": 5}
REC = re.compile(r"STUDENT_CPU ordinal=(\d+) status=(\d+) cycles=(\d+):(\d+) instructions=(\d+):(\d+) "
                 r"ibus_bytes=(\d+):(\d+) dbus_bytes=(\d+):(\d+) dma_bytes=(\d+):(\d+) primitive=(-?\d+) "
                 r"bits=([0-9a-f,]*) selected=([0-9,]*)")
TOK = re.compile(r"STUDENT_NATIVE_TOKEN step=(\d+) token=(\d+)")


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--console", type=Path,
                        default=BUILD / "nanosw-boundary-ref-trace/console.log")
    parser.add_argument("--trace", type=Path,
                        default=BUILD / "nanosw-boundary-ref-trace/port-trace.txt")
    parser.add_argument("--boundary", type=Path,
                        default=BUILD / "nanosw-boundary-trace/boundary_renamed.v")
    parser.add_argument("--output", type=Path, default=HERE / "gate_1000_results.json")
    args = parser.parse_args()

    records = [json.loads(line) for line in (REPO / "data/records/cpu.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    expected = {r["ordinal"]: r for r in records}
    rows = {}
    tokens = []
    complete = False
    native_complete = False
    traffic = []
    for line in args.console.read_text(encoding="utf-8", errors="replace").splitlines():
        match = REC.search(line)
        if match:
            g = match.groups()
            rows[int(g[0])] = dict(status=int(g[1]),
                                   bits=[int(x, 16) for x in g[13].split(",") if x],
                                   selected=[int(x) for x in g[14].split(",") if x],
                                   cycles=int(g[3]),
                                   instructions=int(g[5]),
                                   ibus_bytes=int(g[7]),
                                   dbus_bytes=int(g[9]),
                                   dma_bytes=int(g[11]))
            traffic.append((int(g[3]), int(g[5]), int(g[7]), int(g[9]), int(g[11])))
        token = TOK.search(line)
        if token:
            tokens.append(int(token.group(2)))
        if line.strip() == "STUDENT_CPU_COMPLETE count=1000":
            complete = True
        if line.startswith("STUDENT_NATIVE_CPU_COMPLETE "):
            native_complete = True
    mismatches = []
    for ordinal, record in expected.items():
        got = rows.get(ordinal)
        if got is None:
            mismatches.append(dict(ordinal=ordinal, reason="missing"))
            continue
        obs = record["observation"]
        bits = obs.get("actual_bits") or []
        sel = obs.get("actual_selected") if "actual_selected" in obs else obs.get("selected")
        sel = sel or []
        if (got["status"] != STATUS.get(obs.get("actual_status"), -1)
                or got["bits"] != bits or got["selected"] != sel):
            mismatches.append(dict(ordinal=ordinal, reason="data",
                                   status=got["status"], expected_status=obs.get("actual_status")))
    nano = json.loads((REPO / "data/nano/sessions.json").read_text(encoding="utf-8"))["cpu"]["sessions"][6]["tokens"]
    result = dict(
        schema_version=1,
        kind="candidate-nanosw-full-soc-rtl-boundary-1000-record-uart-check",
        status="RTL_BOUNDARY_REPLAY_ONLY" if len(rows) == 1000 and complete and native_complete and not mismatches and tokens == nano else "FAIL",
        is_routed_gate=False,
        console=str(args.console), console_sha256=sha(args.console),
        trace=str(args.trace), trace_sha256=sha(args.trace) if args.trace.is_file() else None,
        boundary_netlist=str(args.boundary), boundary_sha256=sha(args.boundary) if args.boundary.is_file() else None,
        records_seen=len(rows), record_mismatches=len(mismatches), mismatch_examples=mismatches[:20],
        cpu_complete=complete, native_complete=native_complete,
        nano_expected=nano, nano_actual=tokens, nano_match=tokens == nano,
        traffic=dict(cycles=sum(t[0] for t in traffic), instructions=sum(t[1] for t in traffic),
                     ibus_bytes=sum(t[2] for t in traffic), dbus_bytes=sum(t[3] for t in traffic),
                     dma_bytes=sum(t[4] for t in traffic)),
        note="RTL boundary replay with the reference RTL SDRAM model; 1000 delivered records and the 11-token "
             "weather Nano session are compared. This is NOT a routed or mapped gate-netlist replay. The routed "
             "10x10 gate replay is in progress in fullsoc/routed10_replay; final signoff is not complete.",
    )
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("status", "records_seen", "record_mismatches", "cpu_complete",
                                             "native_complete", "nano_match", "console_sha256")}, indent=2))
    return 0 if result["status"] == "RTL_BOUNDARY_REPLAY_ONLY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
