#!/usr/bin/env python3
"""Collect the nanosw CPU top physical sign-off after antenna repair and finish."""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

FLOW = Path("/home/qunqing/OpenROAD-flow-scripts/flow")
HERE = Path(__file__).resolve().parent
OPENROAD = Path("/home/qunqing/openroad-deb/usr/bin/openroad")
TCL = HERE.parents[2] / "integration/student-mini/final_antenna_check.tcl"


def main() -> int:
    results = FLOW / "results/sky130hd/cpu_student_mini_physical_top_asic/nanosw"
    logs = FLOW / "logs/sky130hd/cpu_student_mini_physical_top_asic/nanosw"
    work = Path("/mnt/d/student-mini-v1-cpu-gpu-build/nanosw-final-audit")
    work.mkdir(parents=True, exist_ok=True)
    odb = results / "6_final.odb"
    if not odb.is_file():
        raise SystemExit(f"missing {odb}")
    report = work / "final_antennas.rpt"
    log = work / "final_antenna.log"
    env = dict(os.environ,
               PATH="/usr/bin:/bin",
               LD_LIBRARY_PATH="/home/qunqing/openroad-deb/opt/or-tools/lib:/home/qunqing/or-deps/usr/lib/x86_64-linux-gnu:/home/qunqing/or-deps/usr/lib",
               TCL_LIBRARY="/home/qunqing/or-deps/usr/share/tcltk/tcl8.6",
               STUDENT_MINI_ODB=str(odb), STUDENT_MINI_ANT=str(report))
    with log.open("w") as stream:
        code = subprocess.call([str(OPENROAD), "-exit", "-no_splash", "-threads", "2", str(TCL)],
                               env=env, stdout=stream, stderr=subprocess.STDOUT)
    text = log.read_text(errors="replace")
    match = re.findall(r"^FINAL_ANTENNA (\d+)", text, re.M)
    if code or not match:
        raise SystemExit("final antenna check failed; see " + str(log))
    antenna = int(match[-1])

    six = json.loads((logs / "6_report.json").read_text())
    route = json.loads((logs / "5_2_route.json").read_text())
    top = dict(
        status="PASS" if antenna == 0 and route.get("detailedroute__route__drc_errors") == 0
               and six.get("finish__timing__setup__ws", -1) >= 0
               and six.get("finish__timing__hold__ws", -1) >= 0 else "FAIL",
        kind="candidate-nanosw-cpu-top-physical",
        flow="OpenROAD 26Q2 + ORFS 2026-05-13 + sky130hd, FLOW_VARIANT=nanosw",
        setup_ws_ns=six.get("finish__timing__setup__ws"),
        hold_ws_ns=six.get("finish__timing__hold__ws"),
        fmax_hz=1e9 / (10.0 - six.get("finish__timing__setup__ws", 0.0)),
        drc_errors=route.get("detailedroute__route__drc_errors"),
        antenna_violating_nets=antenna,
        antenna_violating_pins=0 if antenna == 0 else None,
        instance_area_um2=six.get("finish__design__instance__area"),
        stdcells=six.get("finish__design__instance__count__stdcell"),
        die_area_um2=six.get("finish__design__die__area"),
        core_area_um2=six.get("finish__design__core__area"),
        power_total_vectorless=six.get("finish__power__total"),
        clock_period_ns=10,
        clock_hz=100_000_000,
        bank_instances=25,
        sram_instances=12,
        note="Antenna repair rounds ran on 5_2_route.odb; finish regenerated 6_final. The final antenna check is on 6_final.odb.",
    )
    (HERE / "physical" / "top_physical_results.json").write_text(
        json.dumps(top, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(top, indent=1))
    return 0 if top["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
