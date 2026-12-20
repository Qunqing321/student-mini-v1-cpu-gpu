#!/usr/bin/env python3
"""Antenna-repair round runner for the boundary-10 ECO copy.

Adapted from the working fullsoc_antenna.py runner.  Each round runs in a fresh
OpenROAD process using routed10_antenna_round.tcl; the input ODB is never
modified.  Default/jumper/diode modes are tried before the netlist-changing
upsize/split fallbacks.  A round is accepted only when detailed_route reports
zero DRC violations and antenna violations decrease.

Use --preflight to validate paths and current memory without launching OpenROAD.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

OPENROAD = Path("/home/qunqing/openroad-deb/usr/bin/openroad")
JEMALLOC = Path("/usr/lib/x86_64-linux-gnu/libjemalloc.so.2")
DEFAULT_INPUT = Path("/mnt/e/routed10_eco_psm/6_1_prefill_eco_psm.odb")
DEFAULT_WORK = Path("/mnt/e/routed10_eco_antenna")
DEFAULT_TCL = Path("/mnt/d/student-mini-v1-cpu-gpu/sources/experiments/p3-opt/candidate_nano_sw/report/scripts/routed10_antenna_round.tcl")
DEFAULT_MODES = ("default", "jumper", "diode", "upsize", "split")
MODE_SUFFIX = {"default": "", "jumper": "-jumper", "diode": "-diode", "upsize": "-upsize", "split": "-split"}


def mem_available_mb() -> int:
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) // 1024
    except OSError:
        pass
    return -1


def mem_total_mb() -> int:
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                return int(line.split()[1]) // 1024
    except OSError:
        pass
    return -1


def env_for_round(odb: Path, out: Path, drc: Path, ant: Path, mode: str, max_layer: str, threads: int) -> dict:
    env = dict(os.environ)
    env.update({
        "PATH": "/usr/bin:/bin",
        "LD_LIBRARY_PATH": "/home/qunqing/or-deps/usr/lib/x86_64-linux-gnu:/home/qunqing/openroad-deb/opt/or-tools/lib:/home/qunqing/or-deps/usr/lib",
        "TCL_LIBRARY": "/home/qunqing/or-deps/usr/share/tcltk/tcl8.6",
        "STUDENT_MINI_ODB": str(odb),
        "STUDENT_MINI_OUT": str(out),
        "STUDENT_MINI_DRC": str(drc),
        "STUDENT_MINI_ANT": str(ant),
        "STUDENT_MINI_MAX_LAYER": max_layer,
        "STUDENT_MINI_ANTENNA_MODE": "" if mode == "default" else mode,
        "STUDENT_MINI_DRT_BATCH_SIZE": "64",
    })
    if JEMALLOC.exists():
        env["LD_PRELOAD"] = str(JEMALLOC)
    return env


def child_preexec() -> None:
    # Protect the background routed replays: if the kernel OOM killer fires, it
    # should choose this antenna-repair OpenROAD process, never Vtrace_dut.
    try:
        os.nice(5)
    except OSError:
        pass
    try:
        Path("/proc/self/oom_score_adj").write_text("1000")
    except OSError:
        pass


def stop_proc(proc: subprocess.Popen) -> None:
    try:
        proc.terminate()
    except OSError:
        return
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        try:
            proc.kill()
        except OSError:
            pass


def run_round(index: int, mode: str, odb: Path, work: Path, tcl: Path,
              max_layer: str, threads: int, min_avail_hard_mb: int) -> dict:
    suffix = MODE_SUFFIX.get(mode, "")
    if mode == "default":
        suffix = ""
    out = work / "rounds" / f"5_2_route.antenna{index}{suffix}.odb"
    log = work / "logs" / f"antenna{index}{suffix}.log"
    drc = work / "logs" / f"antenna{index}{suffix}.drc.rpt"
    ant = work / "logs" / f"antenna{index}{suffix}.ant.rpt"
    out.parent.mkdir(parents=True, exist_ok=True)
    log.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    env = env_for_round(odb, out, drc, ant, mode, max_layer, threads)
    print(f"[round {index} {mode}] start {time.strftime('%H:%M:%S')} from {odb} avail={mem_available_mb()} MB", flush=True)
    started = time.monotonic()
    with log.open("w") as f:
        proc = subprocess.Popen([str(OPENROAD), "-exit", "-no_splash", "-threads", str(threads), str(tcl)],
                                cwd=str(work), env=env, stdout=f, stderr=subprocess.STDOUT,
                                preexec_fn=child_preexec)
        hard_abort = False
        while proc.poll() is None:
            time.sleep(5)
            avail_now = mem_available_mb()
            if avail_now >= 0 and avail_now < min_avail_hard_mb:
                print(f"[round {index} {mode}] HARD MEMORY GUARD: MemAvailable={avail_now} MB < {min_avail_hard_mb} MB; terminating antenna OpenROAD", flush=True)
                stop_proc(proc)
                hard_abort = True
                break
    text = log.read_text(errors="replace")
    before = re.findall(r"^STUDENT_MINI_ANTENNA_BEFORE (\d+)", text, re.M)
    after = re.findall(r"^STUDENT_MINI_ANTENNA_AFTER (\d+)", text, re.M)
    violations = re.findall(r"Number of violations = (\d+)", text)
    skipped = "STUDENT_MINI_ANTENNA_ROUND_SKIPPED" in text
    entry = dict(index=index, mode=mode, log=str(log), drc_report=str(drc), ant_report=str(ant),
                 seconds=round(time.monotonic() - started, 1),
                 before=int(before[0]) if before else None,
                 after=int(after[-1]) if after else None,
                 drc=int(violations[-1]) if violations else None,
                 skipped=skipped, returncode=proc.returncode,
                 hard_memory_abort=hard_abort,
                 out=str(out) if out.exists() else None)
    print(f"[round {index} {mode}] done rc={entry['returncode']} before={entry['before']} "
          f"after={entry['after']} drc={entry['drc']} {entry['seconds']}s", flush=True)
    return entry


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    ap.add_argument("--workdir", type=Path, default=DEFAULT_WORK)
    ap.add_argument("--tcl", type=Path, default=DEFAULT_TCL)
    ap.add_argument("--max-layer", default="met5")
    ap.add_argument("--max-rounds", type=int, default=8)
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--modes", default=",".join(DEFAULT_MODES))
    ap.add_argument("--min-avail-mb", type=int, default=24000,
                    help="abort before launching if MemAvailable is below this; protects background replays")
    ap.add_argument("--min-avail-hard-mb", type=int, default=2500,
                    help="proactively terminate the antenna OpenROAD child if MemAvailable drops below this")
    ap.add_argument("--preflight", action="store_true")
    args = ap.parse_args()
    modes = [m.strip() for m in args.modes.split(",") if m.strip()]
    bad = [m for m in modes if m not in MODE_SUFFIX]
    if bad:
        print("bad modes:", bad, file=sys.stderr)
        return 2
    if not args.input.exists():
        print("missing input:", args.input, file=sys.stderr)
        return 2
    if not args.tcl.exists():
        print("missing tcl:", args.tcl, file=sys.stderr)
        return 2
    args.workdir.mkdir(parents=True, exist_ok=True)
    (args.workdir / "rounds").mkdir(exist_ok=True)
    (args.workdir / "logs").mkdir(exist_ok=True)
    avail = mem_available_mb()
    total = mem_total_mb()
    state_path = args.workdir / "antenna_run_state.json"
    state = {
        "input": str(args.input),
        "current_odb": str(args.input),
        "max_layer": args.max_layer,
        "threads": args.threads,
        "max_rounds": args.max_rounds,
        "modes": modes,
        "min_avail_mb": args.min_avail_mb,
        "min_avail_hard_mb": args.min_avail_hard_mb,
        "started": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "rounds": [],
        "status": "PREFLIGHT_ONLY" if args.preflight else "RUNNING",
    }
    print(f"input={args.input} ({args.input.stat().st_size} bytes)")
    print(f"workdir={args.workdir} tcl={args.tcl}")
    print(f"mem_total={total} MB mem_available={avail} MB min_required={args.min_avail_mb} MB")
    print(f"modes={modes} max_rounds={args.max_rounds} threads={args.threads} max_layer={args.max_layer} min_hard_mb={args.min_avail_hard_mb}")
    if args.preflight:
        if avail >= 0 and avail < args.min_avail_mb:
            print("PREFLIGHT_WARN: MemAvailable below threshold; do not launch now (protect background replays)")
        else:
            print("PREFLIGHT_OK: memory window sufficient according to guard")
        return 0
    if avail >= 0 and avail < args.min_avail_mb:
        print(f"ABORT: MemAvailable {avail} MB < {args.min_avail_mb} MB; wait for other heavy jobs to exit", file=sys.stderr)
        return 6
    state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
    odb = args.input
    for index in range(1, args.max_rounds + 1):
        avail = mem_available_mb()
        if avail >= 0 and avail < args.min_avail_mb:
            print(f"ABORT round {index}: MemAvailable {avail} MB < {args.min_avail_mb} MB", file=sys.stderr)
            state["status"] = "ABORTED_MEMORY_GUARD"
            state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
            return 6
        accepted = None
        skipped = False
        round_results = []
        for mode in modes:
            entry = run_round(index, mode, odb, args.workdir, args.tcl, args.max_layer, args.threads,
                              args.min_avail_hard_mb)
            round_results.append(entry)
            state["rounds"].append(entry)
            if entry.get("hard_memory_abort"):
                print(f"ABORT round {index} {mode}: hard memory guard triggered", flush=True)
                state["status"] = "ABORTED_HARD_MEMORY_GUARD"
                state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
                return 7
            if entry["returncode"] != 0 or entry["before"] is None:
                print(f"ERROR: round {index} {mode} failed", flush=True)
                state["status"] = "ERROR"
                state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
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
            state["status"] = "ALL_CLEAN"
            state["current_odb"] = str(odb)
            state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
            return 0
        if accepted is None:
            print(f"ERROR: round {index} no zero-DRC mode", flush=True)
            state["status"] = "NO_ZERO_DRC_MODE"
            state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
            return 3
        odb = Path(accepted["out"])
        state["current_odb"] = str(odb)
        state["accepted_rounds"] = state.get("accepted_rounds", []) + [{
            "round": index, "mode": accepted["mode"], "odb": str(odb),
            "before": accepted["before"], "after": accepted["after"],
        }]
        state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
        print(f"[round {index}] accepted {accepted['mode']} after={accepted['after']}", flush=True)
        if accepted["after"] >= accepted["before"]:
            print("STALLED", flush=True)
            state["status"] = "STALLED"
            state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
            return 4
        if accepted["after"] == 0:
            print("ANTENNA_ZERO", flush=True)
            state["status"] = "ANTENNA_ZERO"
            state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
            return 0
    state["status"] = "ROUND_LIMIT"
    state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
    print("ROUND_LIMIT", flush=True)
    return 5


if __name__ == "__main__":
    raise SystemExit(main())
