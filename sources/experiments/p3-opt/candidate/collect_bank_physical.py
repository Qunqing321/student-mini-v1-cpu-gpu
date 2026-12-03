#!/usr/bin/env python3
"""Aggregate the 25 candidate ROM-bank physical runs.

Reads the ORFS logs/results under ~/OpenROAD-flow-scripts/flow and the
delivered baseline metrics in data/summary/physical.json.
"""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path("/mnt/d/student-mini-v1-cpu-gpu")
FLOW = Path.home() / "OpenROAD-flow-scripts/flow"
DEST = REPO / "sources/experiments/p3-opt/candidate/bank_physical_results.json"

baseline = json.loads((REPO / "data/summary/physical.json").read_text(encoding="utf-8"))
base_banks = {row["bank"]: row for row in baseline["cpu"]["route"].get("rom_banks", [])}

rows = []
for bank in range(25):
    name = f"student_mini_cpu_rom_bank_{bank:02d}"
    logs = FLOW / "logs/sky130hd" / name / "candidate"
    res = FLOW / "results/sky130hd" / name / "candidate"
    row = {"bank": bank, "lef": (res / f"{name}.lef").is_file(), "lib": (res / f"{name}_typ.lib").is_file()}
    route = logs / "5_2_route.json"
    report = logs / "6_report.json"
    if route.is_file():
        d = json.loads(route.read_text())
        row["drc_errors"] = d.get("detailedroute__route__drc_errors")
        row["antenna_violating_nets"] = d.get("detailedroute__antenna__violating__nets")
        row["antenna_violating_pins"] = d.get("detailedroute__antenna__violating__pins")
    if report.is_file():
        d = json.loads(report.read_text())
        row["setup_ws_ns"] = d.get("finish__timing__setup__ws")
        row["hold_ws_ns"] = d.get("finish__timing__hold__ws")
        row["stdcells"] = d.get("finish__design__instance__count__stdcell")
        row["area_um2"] = d.get("finish__design__instance__area")
    b = base_banks.get(bank, {})
    row["baseline_setup_ws_ns"] = b.get("wns_ns")
    row["baseline_hold_ws_ns"] = b.get("hold_wns_ns")
    rows.append(row)

report = {
    "kind": "candidate-rom-bank-physical",
    "flow": "OpenROAD 26Q2 + ORFS 2026-05-13 + bundled sky130hd, NUM_CORES=2",
    "banks": rows,
    "banks_with_abstract": sum(1 for r in rows if r["lef"] and r["lib"]),
    "banks_drc_zero": sum(1 for r in rows if r.get("drc_errors") == 0),
    "banks_antenna_zero": sum(1 for r in rows if r.get("antenna_violating_nets") == 0 and r.get("antenna_violating_pins") == 0),
    "min_setup_ws_ns": min((r["setup_ws_ns"] for r in rows if r.get("setup_ws_ns") is not None), default=None),
    "min_hold_ws_ns": min((r["hold_ws_ns"] for r in rows if r.get("hold_ws_ns") is not None), default=None),
}
DEST.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: report[k] for k in ("banks_with_abstract", "banks_drc_zero", "banks_antenna_zero", "min_setup_ws_ns", "min_hold_ws_ns")}, indent=2))
