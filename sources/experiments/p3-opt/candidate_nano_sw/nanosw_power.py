#!/usr/bin/env python3
"""30-seed routed-gate activity power for the nanosw CPU candidate.

The activity is the nanosw routed netlist's own switching over the 30
P1/P2/P3-MINI-01 seeds (10 seeds each), replayed from the RTL port trace of the
nanosw BIOS.  The 1000-record routed-gate UART replay is the functional gate;
this file measures area/power/energy/traffic side effects.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import re
import subprocess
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
SRAM = REPO / "sources/experiments/p3-opt/candidate/physical/sram/vortex_sp_32x1024_w4_cycle.v"
SRAM_LIB = REPO / "sources/experiments/p3-opt/candidate/physical/sram/vortex_sp_32x1024_w4_TT_1p8V_25C.lib"
OPERATORS = {"p1": "P1-MINI-01", "p2": "P2-MINI-01", "p3": "P3-MINI-01"}
WINDOWS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10,
           331, 332, 333, 334, 335, 336, 337, 338, 339, 340,
           661, 662, 663, 664, 665, 666, 667, 668, 669, 670]
BASELINE_MW = dict(p1=180.29675245740847, p2=180.78779445909186, p3=184.02566716287117)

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
    parser.add_argument("--trace", type=Path, default=BUILD / "nanosw-run/weather/port-trace-inputs.txt")
    parser.add_argument("--console", type=Path, default=BUILD / "nanosw-run/weather/console.log")
    parser.add_argument("--output", type=Path, default=REPO / "sources/experiments/p3-opt/candidate_nano_sw/power_activity_results.json")
    parser.add_argument("--power-only", action="store_true", help="reuse the completed 30-window replay and only run OpenROAD power")
    parser.add_argument("--work-dir", type=Path, default=None, help="fresh or existing gatesim/power work directory")
    parser.add_argument("--gate-bank-dir", type=Path, default=None, help="optional directory with v2 reconstructed gate bank netlists")
    parser.add_argument("--bank-physical-root", type=Path, default=None, help="optional root containing per-bank nanosw physical result dirs")
    parser.add_argument("--physical-variant", default="nanosw", help="ORFS FLOW_VARIANT directory for top and bank physical results (default nanosw; use v2final for full v2 closure)")
    parser.add_argument("--gatesim-timeout-hours", type=float, default=6.0, help="gatesim replay timeout in hours (default 6)")
    args = parser.parse_args()

    top_dir = FLOW / "results/sky130hd" / TOP / args.physical_variant
    top_v, top_odb, top_sdc, top_spef = (top_dir / f"6_final.{e}" for e in ("v", "odb", "sdc", "spef"))
    banks = []
    for i in range(25):
        name = f"student_mini_cpu_rom_bank_{i:02d}"
        directory = (args.bank_physical_root / name) if args.bank_physical_root else (FLOW / "results/sky130hd" / name / args.physical_variant)
        lib = REPO / f"sources/experiments/p3-opt/candidate_nano_sw/physical/banks/{name}/{name}_typ.lib"
        banks.append(dict(index=i, module=name,
                          files={e: directory / f"6_final.{e}" for e in ("v", "odb", "sdc", "spef")},
                          lib=lib))
    instances = bank_instances(top_v)
    if sorted(instances) != sorted(bank["module"] for bank in banks):
        raise SystemExit("routed top does not instantiate exactly the 25 nanosw banks")

    vectors = [json.loads(line) for line in (REPO / "data/golden/vectors.jsonl").read_text().splitlines() if line.strip()]
    workloads = []
    for operator, case in OPERATORS.items():
        rows = [(i, row) for i, row in enumerate(vectors) if row["case"]["id"] == case]
        if sorted(row["seed"] for _, row in rows) != list(range(1, 11)):
            raise SystemExit(f"{case} seeds 1-10 required")
        workloads += [dict(operator=operator, case_id=case, seed=row["seed"], ordinal=i) for i, row in rows]
    if len(workloads) != 30:
        raise SystemExit("expected 30 P1/P2/P3 workloads")
    counters = transcript_counters(args.console)
    if any(w["ordinal"] not in counters for w in workloads):
        raise SystemExit("console is missing one of the 30 traffic counters")

    work = args.work_dir if args.work_dir is not None else (BUILD / "nanosw-gate-power")
    work.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    sim_dir = work / "replay"
    if args.power_only:
        program = json.loads((work / "program/summary.json").read_text())
        sim = json.loads((sim_dir / "gatesim.json").read_text())
        windows = {w["index"]: w for w in sim["windows"]}
    else:
        engine = gp.build_engine(work)
        bank_netlists = [f"{bank['module']}={(args.gate_bank_dir / (bank['module'] + '.v')) if args.gate_bank_dir else bank['files']['v']}" for bank in banks]
        program = gp.compile_netlist(work, top_v, TOP, [SRAM], work / "compile.log",
                                     modules=bank_netlists)
        sim_dir.mkdir(exist_ok=True)
        command = [str(engine), str(program / "program.txt"), str(program / "saifmap.txt"), str(args.trace), str(sim_dir),
                   "--windows", ",".join(map(str, WINDOWS)), "--stop", "--mismatch-log", "200"]
        with (sim_dir / "gatesim.log").open("w") as log:
            code = subprocess.call(command, stdout=log, stderr=subprocess.STDOUT,
                                   timeout=args.gatesim_timeout_hours * 3600)
        sim = json.loads((sim_dir / "gatesim.json").read_text())
        print("replay exit", code, "cycles", sim.get("cycles"), "windows", len(sim.get("windows", [])))
        if code or len(sim.get("windows", [])) != 30:
            raise SystemExit("30-window gate replay did not complete")
        windows = {w["index"]: w for w in sim["windows"]}
    offsets = set()
    for w in workloads:
        window = windows[w["ordinal"] + 1]
        offsets.add(window["end_cycle"] - window["begin_cycle"] - counters[w["ordinal"]])
    if not offsets or min(offsets) < 0 or max(offsets) > 128:
        raise SystemExit(f"window lengths disagree with transcript counters: {sorted(offsets)}")
    instrumentation = sorted(offsets)

    items = []
    for w in workloads:
        out = work / f"{w['operator']}-seed{w['seed']:02d}"
        if args.power_only:
            if not (out / "window.saif").is_file():
                raise SystemExit(f"missing SAIF window {out / 'window.saif'}")
            items.append(out)
            continue
        out.mkdir(exist_ok=True)
        source = sim_dir / f"window-{w['ordinal'] + 1}.saif"
        if not source.is_file():
            raise SystemExit(f"missing SAIF window {source}")
        source.replace(out / "window.saif")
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
            trace_sha256=sha(args.trace),
            activity_sha256=sha(compressed),
            netlist_sha256=sha(top_v), spef_sha256=sha(top_spef),
            begin_cycle=window["begin_cycle"], end_cycle=window["end_cycle"],
            begin_ns=window["begin_cycle"] * 10, end_ns=window["end_cycle"] * 10,
            window_seconds=seconds, rtl_cycles_counter=counters[workload["ordinal"]],
            checked_output_cycles=window["checked_cycles"], output_mismatches=window["mismatched_cycles"],
            total_toggles=window["total_toggles"], total_mw=total_mw,
            dynamic_mw=sum(part["dynamic_mw"] for part in parts),
            leakage_mw=sum(part["leakage_mw"] for part in parts),
            top_mw=top_power[i]["total_mw"], rom_banks_mw=total_mw - top_power[i]["total_mw"],
            annotated_pins=annotated, total_pins=pins,
            annotation_percent=100.0 * annotated / pins,
            unannotated_pins=pins - annotated,
            unannotated_percent=100.0 * (pins - annotated) / pins,
            unannotated_examples=[e for part in parts for e in part["unannotated_examples"]][:20],
            macro_reads=dict(zip([m["name"] for m in program["macro_instances"]], window["macro_reads"])),
            macro_writes=dict(zip([m["name"] for m in program["macro_instances"]], window["macro_writes"])),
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
    deltas = {op: 100.0 * (summary[op]["mean_total_mw"] - BASELINE_MW[op]) / BASELINE_MW[op] for op in OPERATORS}
    report = dict(
        status="PASS" if len(records) == 30 else "FAIL",
        kind="candidate-nanosw-cpu-gate-activity-power",
        target_execution=True,
        note="nanosw routed top + 25 nanosw ROM banks; 30 P1/P2/P3 traffic-counter windows replayed from the "
             "nanosw RTL port trace. Outputs are not compared here; the 1000-record routed-gate UART replay is "
             "the functional gate.",
        trace=str(args.trace), console=str(args.console), physical_variant=args.physical_variant,
        window_instrumentation_cycles=instrumentation,
        corner=gp.CORNER, frequency_hz=100000000,
        macro_power=dict(internal_power_groups_removed=removed,
                         note="OpenRAM analytical internal power excluded; pin switching and leakage retained."),
        records=records, summary=summary,
        baseline_mean_mw=BASELINE_MW,
        delta_vs_baseline_percent=deltas,
        elapsed_seconds=time.monotonic() - started,
    )
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("status", "summary", "delta_vs_baseline_percent")}, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
