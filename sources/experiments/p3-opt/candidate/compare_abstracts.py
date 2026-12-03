#!/usr/bin/env python3
"""Compare newly hardened ROM-bank abstracts with the delivered ones.

Reads the delivered gzipped LEF/LIB under physical/cpu/rom-bank-NN/abstract/
and the ORFS-generated LEF/LIB under flow/results/.../<variant>/.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import re
import sys
from pathlib import Path

REPO = Path("/mnt/d/student-mini-v1-cpu-gpu")
FLOW = Path.home() / "OpenROAD-flow-scripts/flow/results/sky130hd"
VARIANT = sys.argv[1] if len(sys.argv) > 1 else "candidate"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def lef_metrics(text: str):
    size = re.search(r"SIZE\s+([\d.]+)\s+BY\s+([\d.]+)", text)
    pins = len(re.findall(r"^\s*PIN\s+\S+", text, re.M))
    return {"width": float(size.group(1)) if size else None,
            "height": float(size.group(2)) if size else None,
            "pins": pins}


rows = []
for bank in range(25):
    name = f"student_mini_cpu_rom_bank_{bank:02d}"
    d_lef = REPO / f"physical/cpu/rom-bank-{bank:02d}/abstract/{name}.lef.gz"
    d_lib = REPO / f"physical/cpu/rom-bank-{bank:02d}/abstract/{name}_typ.lib.gz"
    n_lef = FLOW / name / VARIANT / f"{name}.lef"
    n_lib = FLOW / name / VARIANT / f"{name}_typ.lib"
    row = {"bank": bank, "new_lef_exists": n_lef.is_file(), "new_lib_exists": n_lib.is_file()}
    if d_lef.is_file() and n_lef.is_file():
        old = gzip.decompress(d_lef.read_bytes())
        new = n_lef.read_bytes()
        row["lef_sha_match"] = sha(old) == sha(new)
        row["old_lef"] = lef_metrics(old.decode(errors="replace"))
        row["new_lef"] = lef_metrics(new.decode(errors="replace"))
    if d_lib.is_file() and n_lib.is_file():
        old = gzip.decompress(d_lib.read_bytes())
        new = n_lib.read_bytes()
        row["lib_sha_match"] = sha(old) == sha(new)
        row["old_lib_bytes"] = len(old)
        row["new_lib_bytes"] = len(new)
    rows.append(row)

report = {
    "variant": VARIANT,
    "banks": rows,
    "lef_sha_matches": sum(1 for r in rows if r.get("lef_sha_match")),
    "lib_sha_matches": sum(1 for r in rows if r.get("lib_sha_match")),
    "same_dimensions": sum(1 for r in rows if r.get("old_lef") and r["old_lef"] == r.get("new_lef")),
}
out = REPO / f"sources/experiments/p3-opt/candidate/abstract_compare_{VARIANT}.json"
out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: report[k] for k in ("variant", "lef_sha_matches", "lib_sha_matches", "same_dimensions")}, indent=2))
for r in rows[:4]:
    print(r)
