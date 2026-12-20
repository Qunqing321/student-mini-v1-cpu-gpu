#!/usr/bin/env python3
"""Antenna-repair rounds for the nanosw CPU top, modelled on the release runner."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import time
from pathlib import Path

FLOW = Path("/home/qunqing/OpenROAD-flow-scripts/flow")
DESIGN = "cpu_student_mini_physical_top_asic"
VARIANT = "v2final"
RESULTS = FLOW / "results/sky130hd" / DESIGN / VARIANT
WORK = Path("/mnt/e/v2_closure/antenna")
TCL = Path("/mnt/d/student-mini-v1-cpu-gpu/sources/integration/student-mini/antenna_round.tcl")
OPENROAD = Path("/home/qunqing/openroad-deb/usr/bin/openroad")
JEMALLOC = Path("/usr/lib/x86_64-linux-gnu/libjemalloc.so.2")
MAX_LAYER = "met5"
MODES = ("", "jumper", "diode", "upsize", "split")
ROUNDS = 8

ENV = {
    "PATH": "/usr/bin:/bin",
    "LD_LIBRARY_PATH": "/home/qunqing/openroad-deb/opt/or-tools/lib:/home/qunqing/or-deps/usr/lib/x86_64-linux-gnu:/home/qunqing/or-deps/usr/lib",
    "TCL_LIBRARY": "/home/qunqing/or-deps/usr/share/tcltk/tcl8.6",
    "LD_PRELOAD": str(JEMALLOC),
    "STUDENT_MINI_MAX_LAYER": MAX_LAYER,
    "STUDENT_MINI_DRT_BATCH_SIZE": "64",
}


def run_round(index: int, mode: str, odb: Path) -> dict:
    suffix = f"-{mode}" if mode else ""
    out = RESULTS / f"5_2_route.antenna{index}{suffix}.odb"
    log = WORK / f"antenna{index}{suffix}.log"
    drc = WORK / f"antenna{index}{suffix}.drc.rpt"
    ant = WORK / f"antenna{index}{suffix}.ant.rpt"
    env = dict(os.environ, **ENV)
    env.update(STUDENT_MINI_ODB=str(odb), STUDENT_MINI_OUT=str(out),
               STUDENT_MINI_DRC=str(drc), STUDENT_MINI_ANT=str(ant),
               STUDENT_MINI_ANTENNA_MODE=mode)
    print(f"[round {index}{suffix}] start {time.strftime('%H:%M:%S')} from {odb.name}", flush=True)
    started = time.monotonic()
    with log.open("w") as f:
        proc = subprocess.Popen([str(OPENROAD), "-exit", "-no_splash", "-threads", "2", str(TCL)],
                                cwd=WORK, env=env, stdout=f, stderr=subprocess.STDOUT)
        while proc.poll() is None:
            time.sleep(20)
    text = log.read_text(errors="replace")
    before = re.findall(r"^STUDENT_MINI_ANTENNA_BEFORE (\d+)", text, re.M)
    after = re.findall(r"^STUDENT_MINI_ANTENNA_AFTER (\d+)", text, re.M)
    violations = re.findall(r"Number of violations = (\d+)", text)
    skipped = "STUDENT_MINI_ANTENNA_ROUND_SKIPPED" in text
    entry = dict(index=index, mode=mode or "default", log=log.name,
                 seconds=round(time.monotonic() - started, 1),
                 before=int(before[0]) if before else None,
                 after=int(after[-1]) if after else None,
                 drc=int(violations[-1]) if violations else None,
                 skipped=skipped, returncode=proc.returncode,
                 out=str(out) if out.exists() else None)
    print(f"[round {index}{suffix}] done rc={proc.returncode} before={entry['before']} "
          f"after={entry['after']} drc={entry['drc']} {entry['seconds']}s", flush=True)
    return entry


def main() -> int:
    WORK.mkdir(parents=True, exist_ok=True)
    odb = RESULTS / "5_2_route.odb"
    for index in range(1, ROUNDS + 1):
        accepted = None
        skipped = False
        results = []
        for mode in MODES:
            entry = run_round(index, mode, odb)
            results.append(entry)
            if entry["returncode"] or entry["before"] is None:
                print(f"ERROR: round {index} {mode or 'default'} failed", flush=True)
                return 2
            if entry["skipped"]:
                skipped = True
                break
            if entry["drc"] == 0 and entry["after"] is not None:
                if accepted is None or entry["after"] < accepted["after"]:
                    accepted = entry
                if entry["after"] < entry["before"]:
                    break
        if skipped:
            print("ALL_CLEAN", flush=True)
            return 0
        if accepted is None:
            print(f"ERROR: round {index} no zero-DRC mode", flush=True)
            return 3
        before_odb = RESULTS / f"5_2_route.before-antenna{index}.odb"
        shutil.move(str(odb), str(before_odb))
        shutil.move(accepted["out"], str(odb))
        print(f"[round {index}] accepted {accepted['mode']} after={accepted['after']}", flush=True)
        if accepted["after"] >= accepted["before"]:
            print("STALLED", flush=True)
            return 4
        if accepted["after"] == 0:
            print("ANTENNA_ZERO", flush=True)
            return 0
    print("ROUND_LIMIT", flush=True)
    return 5


if __name__ == "__main__":
    raise SystemExit(main())
