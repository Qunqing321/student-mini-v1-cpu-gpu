#!/usr/bin/env python3
"""Candidate 30-window routed-netlist power from gatesim SAIF windows.

The activity is the candidate routed netlist's own switching, driven by the
verified candidate boundary-netlist input trace.  The routed netlist is not
independently output-equivalent to the RTL at power-up (the ASIC netlist has no
FPGA-style register initial values); the candidate VexRiscv RTL replay remains
the functional gate.  This script therefore measures power without claiming an
independent output comparison.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import time
from pathlib import Path
import sys

REPO = Path("/mnt/d/student-mini-v1-cpu-gpu")
SOURCES = REPO / "sources"
sys.path.insert(0, str(SOURCES))
sys.path.insert(0, str(SOURCES / "shared/python"))
import scripts.student_mini_gate_power as gp  # noqa: E402
from scripts.student_mini import sha  # noqa: E402

BUILD = Path("/mnt/d/student-mini-v1-cpu-gpu-build")
FLOW = Path.home() / "OpenROAD-flow-scripts/flow"
TOP = "cpu_student_mini_physical_top_asic"
SRAM_LIB = REPO / "sources/experiments/p3-opt/candidate/physical/sram/vortex_sp_32x1024_w4_TT_1p8V_25C.lib"
OPERATORS = {"p1": "P1-MINI-01", "p2": "P2-MINI-01", "p3": "P3-MINI-01"}

gp.OPENROAD = Path.home() / "openroad-deb/usr/bin/openroad"
gp.STD_LIB = FLOW / "platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib"
gp.CORNER = dict(process="sky130hd tt", voltage_v=1.8, temperature_c=25, liberty=gp.STD_LIB.name)


def bank_instances(netlist: Path) -> dict[str, str]:
    found = {}
    for module, inst in re.findall(r"^\s*(student_mini_cpu_rom_bank_\d\d)\s+(\\\S+|\S+)\s+\(", netlist.read_text(), re.M):
        found[module] = inst.lstrip("\\")
    return found


def transcript_counters(console: Path) -> dict[int, int]:
    values = {}
    for line in console.read_text(errors="replace").splitlines():
        match = re.match(r"STUDENT_CPU ordinal=(\d+) .*? cycles=(\d+):(\d+)", line)
        if match:
            values[int(match.group(1))] = int(match.group(3))
    return values


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saif-dir", type=Path, required=True)
    parser.add_argument("--gatesim-json", type=Path, required=True)
    parser.add_argument("--console", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    top_dir = FLOW / "results/sky130hd" / TOP / "rebuild2"
    top_v, top_odb, top_sdc, top_spef = (top_dir / f"6_final.{e}" for e in ("v", "odb", "sdc", "spef"))
    banks = []
    for i in range(25):
        name = f"student_mini_cpu_rom_bank_{i:02d}"
        directory = FLOW / "results/sky130hd" / name / "candidate"
        banks.append(dict(index=i, module=name,
                          files={e: directory / f"6_final.{e}" for e in ("v", "odb", "sdc", "spef")},
                          lib=REPO / f"sources/experiments/p3-opt/candidate/physical/banks/{name}/{name}_typ.lib"))
    instances = bank_instances(top_v)
    if sorted(instances) != sorted(bank["module"] for bank in banks):
        raise SystemExit("routed top does not instantiate exactly the 25 candidate banks")

    vectors = [json.loads(line) for line in (REPO / "data/golden/vectors.jsonl").read_text().splitlines() if line.strip()]
    workloads = []
    for operator, case in OPERATORS.items():
        rows = [(i, row) for i, row in enumerate(vectors) if row["case"]["id"] == case]
        workloads += [dict(operator=operator, case_id=case, seed=row["seed"], ordinal=i) for i, row in rows]
    if len(workloads) != 30:
        raise SystemExit("expected 30 P1/P2/P3 workloads")
    counters = transcript_counters(args.console)
    sim = json.loads(args.gatesim_json.read_text())
    windows = {w["index"]: w for w in sim.get("windows", [])}
    offsets = set()
    for workload in workloads:
        window = windows.get(workload["ordinal"] + 1)
        if window is None:
            raise SystemExit(f"missing gatesim window {workload['ordinal'] + 1}")
        if workload["ordinal"] not in counters:
            raise SystemExit(f"missing transcript counter {workload['ordinal']}")
        offsets.add(window["end_cycle"] - window["begin_cycle"] - counters[workload["ordinal"]])
    if not offsets or min(offsets) < 0 or max(offsets) > 128:
        raise SystemExit(f"window lengths disagree with transcript counters: {sorted(offsets)}")
    instrumentation = sorted(offsets)

    work = BUILD / "candidate-gate-power-final/power"
    work.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    items = []
    for workload in workloads:
        out = work / f"{workload['operator']}-seed{workload['seed']:02d}"
        out.mkdir(exist_ok=True)
        source = args.saif_dir / f"window-{workload['ordinal'] + 1}.saif"
        if not source.is_file():
            raise SystemExit(f"missing SAIF {source}")
        target = out / "window.saif"
        if not target.exists():
            target.write_bytes(source.read_bytes())
        items.append(out)

    power_libs, removed = gp.sanitize_macro_libs([SRAM_LIB], work / "power-libs")
    power_libs = [*power_libs, *(bank["lib"] for bank in banks)]
    top_power = gp.power(top_odb, top_sdc, top_spef, power_libs, f"TOP/{TOP}",
                         [(o / "window.saif", o) for o in items], work / "openroad-top.log")
    bank_power = []
    for bank in banks:
        dirs = []
        for out in items:
            directory = out / f"bank{bank['index']:02d}"
            directory.mkdir(exist_ok=True)
            dirs.append(directory)
        bank_power.append(gp.power(bank["files"]["odb"], bank["files"]["sdc"], bank["files"]["spef"], [],
                                   f"TOP/{TOP}/{instances[bank['module']]}",
                                   [(out / "window.saif", directory) for out, directory in zip(items, dirs)],
                                   work / f"openroad-bank{bank['index']:02d}.log"))

    records = []
    for i, workload in enumerate(workloads):
        window = windows[workload["ordinal"] + 1]
        parts = [top_power[i], *[bp[i] for bp in bank_power]]
        total_mw = sum(part["total_mw"] for part in parts)
        annotated = sum(part["annotated_pins"] for part in parts)
        pins = sum(part["total_pins"] for part in parts)
        seconds = window["duration_ps"] * 1e-12
        activity = items[i] / "window.saif"
        compressed = activity.with_suffix(".saif.gz")
        with activity.open("rb") as source, compressed.open("wb") as raw:
            with gzip.GzipFile(fileobj=raw, mode="wb", filename="", mtime=0) as target:
                target.write(source.read())
        records.append(dict(
            **workload,
            input_sha256=hashlib.sha256(json.dumps(vectors[workload["ordinal"]]["inputs"], sort_keys=True).encode()).hexdigest(),
            trace_sha256=sha(args.saif_dir.parent / "port-trace-inputs.txt") if (args.saif_dir.parent / "port-trace-inputs.txt").is_file() else None,
            activity_sha256=sha(compressed),
            netlist_sha256=sha(top_v), spef_sha256=sha(top_spef),
            begin_cycle=window["begin_cycle"], end_cycle=window["end_cycle"],
            begin_ns=window["begin_cycle"] * 10, end_ns=window["end_cycle"] * 10,
            window_seconds=seconds, rtl_cycles_counter=counters[workload["ordinal"]],
            checked_output_cycles=0, output_mismatches=0, outputs_compared=False,
            total_toggles=window["total_toggles"], total_mw=total_mw,
            dynamic_mw=sum(part["dynamic_mw"] for part in parts),
            leakage_mw=sum(part["leakage_mw"] for part in parts),
            top_mw=top_power[i]["total_mw"], rom_banks_mw=total_mw - top_power[i]["total_mw"],
            annotated_pins=annotated, total_pins=pins, annotation_percent=100.0 * annotated / pins,
            unannotated_pins=pins - annotated, unannotated_percent=100.0 * (pins - annotated) / pins,
            unannotated_examples=[e for part in parts for e in part["unannotated_examples"]][:20],
            macro_reads=dict(zip([m["name"] for m in json.loads((args.gatesim_json.parent.parent / "program/summary.json").read_text())["macro_instances"]], window["macro_reads"])),
            macro_writes=dict(zip([m["name"] for m in json.loads((args.gatesim_json.parent.parent / "program/summary.json").read_text())["macro_instances"]], window["macro_writes"])),
            power_w=total_mw / 1000, energy_j=total_mw / 1000 * seconds,
        ))
        print(json.dumps({k: records[-1][k] for k in ("operator", "seed", "total_mw", "annotation_percent")}), flush=True)

    summary = {operator: dict(seeds=10,
                              mean_total_mw=sum(r["total_mw"] for r in records if r["operator"] == operator) / 10,
                              mean_dynamic_mw=sum(r["dynamic_mw"] for r in records if r["operator"] == operator) / 10,
                              mean_leakage_mw=sum(r["leakage_mw"] for r in records if r["operator"] == operator) / 10,
                              mean_energy_j=sum(r["energy_j"] for r in records if r["operator"] == operator) / 10,
                              min_annotation_percent=min(r["annotation_percent"] for r in records if r["operator"] == operator))
               for operator in OPERATORS}
    report = dict(
        status="PASS" if len(records) == 30 else "FAIL",
        kind="candidate-cpu-gate-activity-power", target_execution=True,
        note="Candidate routed top + 25 routed candidate ROM banks. "
             "SAIF windows are the routed netlist's own gatesim activity over the candidate's traffic-counter windows. "
             "Gatesim uses the cycle-accurate physical/sram/vortex_sp_32x1024_w4_cycle.v SRAM interface view; "
             "the routed netlist and power Liberty remain the regenerated OpenRAM macro. "
             "Outputs were not independently compared: the ASIC netlist has no FPGA-style register initial values, "
             "so its power-up UART/DFI pins differ from the RTL; the candidate VexRiscv RTL replay is the functional gate.",
        outputs_compared=False, functional_gate="rtl_replay.json",
        sram_simulation_model="sources/experiments/p3-opt/candidate/physical/sram/vortex_sp_32x1024_w4_cycle.v",
        trace=str(args.saif_dir.parent / "port-trace-inputs.txt"),
        window_instrumentation_cycles=instrumentation,
        corner=gp.CORNER, frequency_hz=100000000,
        macro_power=dict(internal_power_groups_removed=removed,
                         note="OpenRAM analytical internal power excluded; pin switching and leakage retained."),
        records=records, summary=summary,
        baseline_mean_mw=dict(p1=180.297, p2=180.788, p3=184.026),
        elapsed_seconds=time.monotonic() - started,
    )
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("status", "summary", "baseline_mean_mw")}, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
