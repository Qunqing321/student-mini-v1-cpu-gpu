#!/usr/bin/env python3
"""Collect the 25 nanosw ROM-bank physical results and abstract views."""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

WSL = Path(r"\\wsl.localhost\Ubuntu\home\qunqing\OpenROAD-flow-scripts\flow")
HERE = Path(__file__).resolve().parent
OUT = HERE / "physical" / "banks"
BASELINE = HERE.parent / "candidate" / "physical" / "banks"


def pins(lef: Path) -> dict[str, list[str]]:
    text = lef.read_text(errors="replace")
    found = {}
    for match in re.finditer(r"^\s*PIN\s+(\S+)\s*\n(.*?)^\s*END\s+\1", text, re.M | re.S):
        found[match.group(1)] = re.findall(
            r"RECT\s+([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)", match.group(2))
    return found


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for index in range(25):
        name = f"student_mini_cpu_rom_bank_{index:02d}"
        results = WSL / "results/sky130hd" / name / "nanosw"
        logs = WSL / "logs/sky130hd" / name / "nanosw"
        row = dict(index=index, module=name,
                   lef=(results / f"{name}.lef").is_file(),
                   lib=(results / f"{name}_typ.lib").is_file())
        if (results / f"{name}.lef").is_file():
            (OUT / name).mkdir(parents=True, exist_ok=True)
            shutil.copy2(results / f"{name}.lef", OUT / name / f"{name}.lef")
            shutil.copy2(results / f"{name}_typ.lib", OUT / name / f"{name}_typ.lib")
            new_pins = pins(results / f"{name}.lef")
            base_pins = pins(BASELINE / name / f"{name}.lef")
            row["pin_count"] = len(new_pins)
            row["pin_positions_match_delivered"] = new_pins == base_pins
        report = logs / "6_report.json"
        if report.is_file():
            data = json.loads(report.read_text())
            row.update(setup_ws_ns=data.get("finish__timing__setup__ws"),
                       hold_ws_ns=data.get("finish__timing__hold__ws"),
                       stdcells=data.get("finish__design__instance__count__stdcell"),
                       area_um2=data.get("finish__design__instance__area"))
        route = logs / "5_2_route.json"
        if route.is_file():
            data = json.loads(route.read_text())
            row.update(drc_errors=data.get("detailedroute__route__drc_errors"),
                       antenna_violating_nets=data.get("detailedroute__antenna__violating__nets"),
                       antenna_violating_pins=data.get("detailedroute__antenna__violating__pins"))
        rows.append(row)
        print(json.dumps({k: row.get(k) for k in ("index", "lef", "lib", "drc_errors",
                                                  "antenna_violating_nets", "setup_ws_ns",
                                                  "hold_ws_ns", "pin_positions_match_delivered")}))

    summary = dict(
        status="PASS" if all(r.get("lef") and r.get("lib") and r.get("drc_errors") == 0
                             and r.get("antenna_violating_nets") == 0
                             and r.get("setup_ws_ns", -1) > 0 and r.get("hold_ws_ns", -1) > 0
                             for r in rows) else "FAIL",
        kind="candidate-nanosw-rom-bank-physical",
        flow="OpenROAD 26Q2 + ORFS 2026-05-13 + sky130hd, FLOW_VARIANT=nanosw",
        banks=rows,
        banks_with_abstract=sum(r.get("lef") and r.get("lib") for r in rows),
        banks_drc_zero=sum(r.get("drc_errors") == 0 for r in rows),
        banks_antenna_zero=sum(r.get("antenna_violating_nets") == 0 for r in rows),
        min_setup_ws_ns=min(r["setup_ws_ns"] for r in rows),
        min_hold_ws_ns=min(r["hold_ws_ns"] for r in rows),
        pin_positions_match_delivered=sum(bool(r.get("pin_positions_match_delivered")) for r in rows),
        note="The nanosw bank pin positions differ from the delivered candidate banks, so the CPU top was rerouted; the abstract LEF/LIB are collected here.",
    )
    (HERE / "physical" / "bank_physical_results.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("status", "banks_with_abstract",
                                              "banks_drc_zero", "banks_antenna_zero",
                                              "min_setup_ws_ns", "min_hold_ws_ns",
                                              "pin_positions_match_delivered")}, indent=2))
    return 0 if summary["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
