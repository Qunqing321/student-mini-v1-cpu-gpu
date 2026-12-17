#!/usr/bin/env python3
import re
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = Path(os.environ.get("ABLATION_ROOT", r"E:/candidate_nano_sw_report/ablations"))
variants = ["full_check", "p3_only", "nano_only", "flags_off", "baseline_flags_on"]
recs = {}
for v in variants:
    p = ROOT / "logs" / f"ablation_v2_{v}_console.log"
    if not p.is_file():
        p = BASE / v / "run_weather/console.log"
    if not p.is_file():
        p = ROOT / "logs" / f"ablation_{v}_console.log"
    if not p.is_file():
        print("MISSING", v, p)
        continue
    s = p.read_text(encoding="utf-8", errors="replace")
    d = {}
    for l in s.splitlines():
        if l.startswith("STUDENT_CPU ordinal="):
            m = re.match(r"STUDENT_CPU ordinal=(\d+) status=(\d+).*?primitive=(-?\d+) bits=(\S*) selected=(\S*)", l)
            if m:
                d[int(m.group(1))] = (m.group(2), m.group(3), m.group(4), m.group(5))
    toks = re.findall(r"STUDENT_NATIVE_TOKEN step=\d+ token=(\d+)", s)
    recs[v] = (d, toks)
    print(v, "records", len(d), "tokens", len(toks))

base = recs["full_check"]
for v in variants[1:]:
    d, toks = recs[v]
    mism = [o for o in base[0] if o not in d or d[o] != base[0][o]]
    print(v, "vs full_check mismatched record payloads:", len(mism), "tokens equal:", toks == base[1])
