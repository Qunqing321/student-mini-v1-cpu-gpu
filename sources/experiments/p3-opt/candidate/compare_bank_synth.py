#!/usr/bin/env python3
"""Compare synthesized ROM-bank structure between baseline and candidate.

For each of the 25 banks, compare the yosys cell histogram.  Identical
histograms mean the ROM decoder/mux structure is unchanged and only the
stored constants differ, which is the precondition for arguing that the
hardened macro abstracts can be reused.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

OUT = Path("/mnt/d/student-mini-v1-cpu-gpu-build/bank-synth")
DEST = Path("/mnt/d/student-mini-v1-cpu-gpu/sources/experiments/p3-opt/candidate/bank_synth.json")


def parse(path: Path):
    text = path.read_text(errors="replace")
    m = re.search(r"^\s*(\d+)\s+cells\s*$", text, re.M)
    total = int(m.group(1)) if m else None
    hist = {}
    if m:
        tail = text[m.end():]
        for count, name in re.findall(r"^\s*(\d+)\s+(\$?[A-Za-z0-9_]+)\s*$", tail, re.M):
            if name in ("wires", "bits", "ports", "cells"):
                break
            hist[name] = int(count)
    return total, hist


rows = []
for bank in range(25):
    b_total, b_hist = parse(OUT / f"baseline_{bank:02d}.stat")
    c_total, c_hist = parse(OUT / f"candidate_{bank:02d}.stat")
    rows.append({
        "bank": bank,
        "baseline_cells": b_total,
        "candidate_cells": c_total,
        "same_total": b_total == c_total,
        "same_histogram": b_hist == c_hist,
    })

report = {
    "banks": rows,
    "same_total_all": all(r["same_total"] for r in rows),
    "same_histogram_all": all(r["same_histogram"] for r in rows),
    "sample_histogram": parse(OUT / "baseline_00.stat")[1],
}
DEST.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: report[k] for k in ("same_total_all", "same_histogram_all")}, indent=2))
print("sample bank0 cells:", report["sample_histogram"])
