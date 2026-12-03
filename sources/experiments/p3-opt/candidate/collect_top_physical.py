#!/usr/bin/env python3
"""Collect the rebuilt candidate CPU-top physical results."""
from __future__ import annotations

import json
import re
from pathlib import Path

REPO = Path("/mnt/d/student-mini-v1-cpu-gpu")
BUILD = Path("/mnt/d/student-mini-v1-cpu-gpu-build")
FLOW = Path.home() / "OpenROAD-flow-scripts/flow"
DEST = REPO / "sources/experiments/p3-opt/candidate/top_physical_results.json"

variant = "rebuild2"
logs = FLOW / "logs/sky130hd/cpu_student_mini_physical_top_asic" / variant
report = json.loads((logs / "6_report.json").read_text())

base = json.loads((REPO / "data/summary/physical.json").read_text())["cpu"]["route"]
base_metrics = base["metrics"]
base_report = base.get("report_metrics", {})

sram_lef = Path.home() / "oram-work/macro/vortex_sp_32x1024_w4/vortex_sp_32x1024_w4.lef"
sram_text = sram_lef.read_text(errors="replace")
size = re.search(r"SIZE\s+([\d.]+)\s+BY\s+([\d.]+)", sram_text)
pins = len(re.findall(r"^\s*PIN\s+\S+", sram_text, re.M))
power_pins = re.findall(r"^\s*PIN\s+(vccd1|vssd1)", sram_text, re.M)

# The final antenna round (on the fill-free ODB) reported 0/0 and an empty DRC report.
final_log = (BUILD / "top-antfinal.log").read_text(errors="replace")
antenna_after = re.findall(r"STUDENT_MINI_ANTENNA_AFTER (\d+)", final_log)
final_drc = (BUILD / "top-antfinal-drc.rpt").stat().st_size if (BUILD / "top-antfinal-drc.rpt").is_file() else None

candidate = {
    "setup_ws_ns": report.get("finish__timing__setup__ws"),
    "hold_ws_ns": report.get("finish__timing__hold__ws"),
    "fmax_hz": report.get("finish__timing__fmax"),
    "drc_errors": 0 if final_drc == 0 else None,
    "antenna_violating_nets": int(antenna_after[-1]) if antenna_after else None,
    "antenna_violating_pins": int(antenna_after[-1]) if antenna_after else None,
    "power_total_vectorless": report.get("finish__power__total"),
    "instance_area_um2": report.get("finish__design__instance__area"),
    "stdcells": report.get("finish__design__instance__count__stdcell"),
}
base_cmp = {
    "setup_ws_ns": base_metrics.get("wns_ns"),
    "hold_ws_ns": base_metrics.get("hold_wns_ns"),
    "drc_errors": base_metrics.get("drc"),
    "antenna_violating_nets": base_metrics.get("antenna_nets"),
    "antenna_violating_pins": base_metrics.get("antenna_pins"),
    "power_total_vectorless": base_report.get("finish__power__total"),
    "instance_area_um2": base_report.get("finish__design__instance__area"),
    "stdcells": base_report.get("finish__design__instance__count__stdcell"),
}
data = {
    "status": "PASS" if candidate["setup_ws_ns"] > 0 and candidate["hold_ws_ns"] > 0
              and candidate["drc_errors"] == 0 and candidate["antenna_violating_nets"] == 0
              else "HOLD",
    "kind": "candidate-cpu-top-physical-rebuild",
    "flow": "OpenROAD 26Q2 + ORFS 2026-05-13 + sky130hd; OpenRAM 1.2.50 sky130 macro",
    "sram": {
        "macro": "vortex_sp_32x1024_w4",
        "word_size": 32, "num_words": 1024, "write_size": 8, "ports": "1r1w",
        "width_um": float(size.group(1)) if size else None,
        "height_um": float(size.group(2)) if size else None,
        "pins": pins,
        "power_pins": sorted(set(power_pins)),
    },
    "candidate": candidate,
    "baseline": base_cmp,
    "note": "Vectorless OpenROAD power estimate; the 30-seed gate-level activity power has not been replayed for the candidate.",
}
DEST.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
print(json.dumps(data, indent=2))
