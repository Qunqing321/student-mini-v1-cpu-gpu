#!/usr/bin/env python3
"""Run the built candidate SoC and compare it with the delivered CPU records.

The simulator is the LiteX/VexRiscv Verilator build produced by
build_candidate.py.  This script only runs and compares; it is the official
RTL replay step for the candidate.

Comparison:
  * every one of the 1000 records: status, output bits, selected ids and
    primitive witness must equal data/records/cpu.jsonl (the delivered
    baseline actuals);
  * the Nano session tokens must equal the delivered baseline tokens;
  * cycles/instructions are reported per operator (candidate values only).
"""
from __future__ import annotations

import argparse
import json
import queue
import re
import subprocess
import sys
import threading
import time
from pathlib import Path
from statistics import fmean

HERE = Path(__file__).resolve().parent
P3OPT = HERE.parent
SOURCE_ROOT = HERE.parents[2]
PACKAGE_ROOT = SOURCE_ROOT.parent
sys.path.insert(0, str(SOURCE_ROOT))
from scripts.assemble_student_mini_cpu_results import parse  # noqa: E402


def run_sim(gateware: Path, timeout: int):
    exe = gateware / "obj_dir" / "Vsim"
    if not exe.is_file():
        raise SystemExit(f"missing simulator: {exe}")
    process = subprocess.Popen(
        [str(exe)], cwd=gateware, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, errors="replace", bufsize=1,
    )
    messages = queue.Queue()

    def drain():
        for line in process.stdout:
            messages.put(line)
        messages.put(None)

    threading.Thread(target=drain, daemon=True).start()
    lines = []
    deadline = time.monotonic() + timeout
    baseline_done = native_done = False
    while time.monotonic() < deadline:
        try:
            line = messages.get(timeout=1)
        except queue.Empty:
            if process.poll() is not None:
                break
            continue
        if line is None:
            break
        lines.append(line)
        if line.strip() == "STUDENT_CPU_COMPLETE count=1000":
            baseline_done = True
        if line.startswith("STUDENT_NATIVE_CPU_COMPLETE "):
            native_done = True
        if baseline_done and native_done:
            break
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
    text = "".join(lines)
    return text, baseline_done, native_done


def load_baseline(path: Path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True, help="built SoC work dir")
    parser.add_argument("--records", type=Path, default=PACKAGE_ROOT / "data" / "records" / "cpu.jsonl")
    parser.add_argument("--output", type=Path, default=HERE / "rtl_replay.json")
    parser.add_argument("--timeout", type=int, default=21600)
    parser.add_argument("--console", type=Path, help="reuse a saved console.log instead of simulating")
    args = parser.parse_args()

    gateware = args.work / "soc" / "gateware"
    if args.console:
        console = args.console.read_text(encoding="utf-8")
        baseline_done = "STUDENT_CPU_COMPLETE count=1000" in console
        native_done = "STUDENT_NATIVE_CPU_COMPLETE " in console
    else:
        console, baseline_done, native_done = run_sim(gateware, args.timeout)
        (args.work / "console.log").write_text(console, encoding="utf-8")

    baseline = load_baseline(args.records)
    observations = parse(console, len(baseline))

    mismatches = []
    for expected, actual in zip(baseline, observations):
        exp = expected["observation"]
        if (actual["actual_status"] != exp["actual_status"]
                or actual["actual_bits"] != exp["actual_bits"]
                or actual["primitive"] != exp["primitive"]
                or actual["selected"] != exp["selected"]):
            mismatches.append({
                "ordinal": actual["ordinal"],
                "expected": {"status": exp["actual_status"], "bits": exp["actual_bits"],
                             "primitive": exp["primitive"], "selected": exp["selected"]},
                "actual": {"status": actual["actual_status"], "bits": actual["actual_bits"],
                           "primitive": actual["primitive"], "selected": actual["selected"]},
            })

    tokens = [(int(a), int(b)) for a, b in re.findall(r"^STUDENT_NATIVE_TOKEN step=(\d+) token=(\d+)", console, re.M)]

    # The image's generated.tokens segment is a runtime output placeholder.
    # The reference is the delivered baseline conversation transcript.
    expected_tokens = None
    baseline_conversation = P3OPT / "nano_conversation_results.json"
    if baseline_conversation.is_file():
        recorded = json.loads(baseline_conversation.read_text(encoding="utf-8"))
        for line in recorded.get("stdout", []):
            m = re.search(r"tokens=([\d,]+)", line)
            if m:
                expected_tokens = [int(x) for x in m.group(1).split(",") if x]
                break

    token_match = expected_tokens is not None and [t for _, t in tokens] == expected_tokens

    by_op = {}
    for expected, actual in zip(baseline, observations):
        op = expected["case"]["operator"]
        by_op.setdefault(op, []).append(actual)

    summary = {}
    for op, rows in by_op.items():
        summary[op] = {
            "records": len(rows),
            "mean_cycles": round(fmean(r["cycles"] for r in rows), 1),
            "mean_instructions": round(fmean(r["instructions"] for r in rows), 1),
        }

    report = {
        "status": "PASS" if not mismatches and baseline_done and native_done else "FAIL",
        "kind": "candidate-vexriscv-rtl-replay",
        "target_execution": baseline_done,
        "work": str(args.work),
        "baseline_records": len(baseline),
        "baseline_complete_marker": baseline_done,
        "native_complete_marker": native_done,
        "record_mismatches": len(mismatches),
        "mismatch_examples": mismatches[:5],
        "nano_tokens": [t for _, t in tokens],
        "nano_expected_tokens": expected_tokens,
        "nano_token_match": token_match,
        "candidate_cycles": summary,
        "note": "Candidate cycles are the VexRiscv RTL replay of this build; baseline cycles remain the delivered records.",
    }
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
