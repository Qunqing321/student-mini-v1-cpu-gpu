#!/usr/bin/env python3
"""Summarize ablation weather replay console logs."""
import csv
import json
import re
import sys
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_default_abl = ROOT / "ablations"
if not _default_abl.exists():
    _default_abl = Path(r"E:/candidate_nano_sw_report/ablations")
BASE = Path(os.environ.get("ABLATION_ROOT", str(_default_abl)))
OUT = ROOT / "measurements/d3_ablation_results.json"
variants = sys.argv[1:] or ["full_check", "p3_only", "nano_only"]

rows = []
for v in variants:
    p = ROOT / "logs" / f"ablation_v2_{v}_console.log"
    if not p.is_file():
        p = BASE / v / "run_weather" / "console.log"
    if not p.is_file():
        p = ROOT / "logs" / f"ablation_{v}_console.log"
    if not p.is_file():
        print("MISSING", v, p)
        continue
    s = p.read_text(encoding="utf-8", errors="replace")
    recs = {}
    for m in re.finditer(r"STUDENT_CPU ordinal=(\d+) status=(\d+) cycles=0:(\d+)", s):
        recs[int(m.group(1))] = {"status": int(m.group(2)), "cycles": int(m.group(3))}
    def mean(ords):
        vals = [recs[o]["cycles"] for o in ords if o in recs]
        return sum(vals) / len(vals) if vals else None
    p1 = mean(range(0, 330))
    p2 = mean(list(range(330, 660)) + list(range(990, 1000)))
    p3 = mean(range(660, 990))
    mn = re.search(r"STUDENT_NATIVE_CPU status=(\d+) count=(\d+) cycles=0:(\d+)", s)
    tokens = re.findall(r"STUDENT_NATIVE_TOKEN step=(\d+) token=(\d+)", s)
    ops = {m.group(1): int(m.group(2)) for m in re.finditer(r"STUDENT_NATIVE_OPERATOR op=(\d+) cycles=0:(\d+)", s)}
    row = {
        "variant": v,
        "record_lines": len(recs),
        "p1_mean_cycles": round(p1, 2) if p1 else None,
        "p2_mean_cycles": round(p2, 2) if p2 else None,
        "p3_mean_cycles": round(p3, 2) if p3 else None,
        "all_record_mismatches": sum(1 for o, r in recs.items() if r["status"] not in (0, 1, 2, 4, 5)),
        "nano_status": int(mn.group(1)) if mn else None,
        "nano_count": int(mn.group(2)) if mn else None,
        "nano_cycles": int(mn.group(3)) if mn else None,
        "nano_tokens": [int(t[1]) for t in tokens],
        "nano_operator_cycles": ops,
    }
    rows.append(row)

OUT.write_text(json.dumps({"variants": rows}, indent=2, ensure_ascii=False), encoding="utf-8")
with (ROOT / "measurements/d3_ablation_results.csv").open("w", newline="", encoding="utf-8") as f:
    if rows:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
for r in rows:
    print(r)
