#!/usr/bin/env python3
"""Bit-exact host check for the candidate CPU P3 optimization.

This harness compiles the frozen baseline (software/student_mini_scalar.c +
software/operator_scalar.c) and the candidate P3 kernel, then replays every
delivered vector through both implementations.  It is a host reference check,
not VexRiscv RTL evidence.  The target RTL replay still has to be run in the
official build environment to claim cycles/power.

Run from WSL/Linux with a host C compiler available, e.g.:

    python3 sources/experiments/p3-opt/run_p3_opt.py
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE_ROOT = HERE.parents[1]          # sources/
PACKAGE_ROOT = SOURCE_ROOT.parent      # package root
sys.path.insert(0, str(SOURCE_ROOT))
from scripts.export_student_mini_input import encode  # noqa: E402


class Result(ctypes.Structure):
    _fields_ = [
        ("status", ctypes.c_uint32),
        ("count", ctypes.c_uint32),
        ("selected_count", ctypes.c_uint32),
        ("output", ctypes.c_uint16 * 32),
        ("selected", ctypes.c_uint8 * 8),
        ("primitive", ctypes.c_int32),
    ]


STATUS = {
    "OK": 0,
    "BAD_DESCRIPTOR": 1,
    "BAD_LENGTH": 2,
    "BAD_PAGE": 3,
    "NUMERIC_ERROR": 4,
    "BUS_ERROR": 5,
}


def compile_libraries(cc: str, work: Path, opt_flags: list[str]) -> tuple[Path, Path]:
    include = [
        "-I", str(SOURCE_ROOT / "software"),
        "-I", str(SOURCE_ROOT / "software" / "include"),
        "-I", str(HERE / "include"),
    ]
    common = [
        cc, "-std=c11", "-fPIC", "-ffp-contract=off", "-fno-fast-math",
        *include,
    ]
    baseline_src = [
        str(SOURCE_ROOT / "software" / "student_mini_scalar.c"),
        str(SOURCE_ROOT / "software" / "operator_scalar.c"),
    ]
    opt_src = str(HERE / "student_mini_scalar_p3_opt.c")

    baseline_so = work / "baseline.so"
    subprocess.run(
        [*common, "-O2", "-shared", *baseline_src, "-o", str(baseline_so)],
        check=True,
    )

    baseline_objs = []
    for index, source in enumerate(baseline_src):
        obj = work / f"baseline{index}.o"
        subprocess.run(
            [*common, "-O2", "-c", source, "-o", str(obj)],
            check=True,
        )
        baseline_objs.append(str(obj))
    opt_obj = work / "p3_opt.o"
    subprocess.run(
        [
            *common, *opt_flags,
            "-c", opt_src, "-o", str(opt_obj),
        ],
        check=True,
    )
    opt_so = work / "p3_opt.so"
    subprocess.run(
        [*common, "-shared", *baseline_objs, str(opt_obj), "-o", str(opt_so)],
        check=True,
    )
    return baseline_so, opt_so


def bind(path: Path, symbol: str):
    library = ctypes.CDLL(str(path))
    fn = getattr(library, symbol)
    fn.argtypes = [ctypes.c_void_p, ctypes.POINTER(Result)]
    fn.restype = None
    return library, fn


def run(fn, record: bytes) -> tuple[tuple, int]:
    buffer = ctypes.create_string_buffer(record, len(record))
    result = Result()
    start = time.perf_counter_ns()
    fn(buffer, ctypes.byref(result))
    elapsed = time.perf_counter_ns() - start
    value = (
        result.status,
        result.count,
        tuple(result.output[: result.count]),
        tuple(result.selected[: result.selected_count]),
        result.primitive,
    )
    return value, elapsed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--vectors",
        type=Path,
        default=PACKAGE_ROOT / "data" / "golden" / "vectors.jsonl",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=HERE / "results.json",
    )
    parser.add_argument("--cc", default=os.environ.get("CC", "gcc"))
    parser.add_argument(
        "--opt-flags",
        default="-O3 -finline-functions -funroll-loops",
        help="CFLAGS for the candidate P3 translation unit",
    )
    args = parser.parse_args()

    rows = [
        json.loads(line)
        for line in args.vectors.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    p3_rows = [row for row in rows if row["case"]["operator"] == "p3"]
    if len(p3_rows) != len(rows):
        pass  # full-vector check is intentional

    if shutil.which(args.cc) is None:
        raise SystemExit(f"C compiler not found: {args.cc}")

    with tempfile.TemporaryDirectory(prefix="p3-opt-") as temp:
        work = Path(temp)
        baseline_so, opt_so = compile_libraries(args.cc, work, args.opt_flags.split())
        _baseline_lib, baseline_fn = bind(baseline_so, "student_mini_execute")
        _opt_lib, opt_fn = bind(opt_so, "student_mini_execute_opt")

        mismatches = []
        p3_mismatches = []
        p1p2_mismatches = []
        golden_pass = 0
        golden_fail = 0
        unsupported_bus = 0
        baseline_ns_p3 = 0
        opt_ns_p3 = 0
        p3_count = 0

        for ordinal, row in enumerate(rows):
            record = encode(row, ordinal)
            baseline_value, baseline_elapsed = run(baseline_fn, record)
            opt_value, opt_elapsed = run(opt_fn, record)
            operator = row["case"]["operator"]
            if operator == "p3":
                p3_count += 1
                baseline_ns_p3 += baseline_elapsed
                opt_ns_p3 += opt_elapsed
            if baseline_value != opt_value:
                item = {
                    "case": row["case"]["id"],
                    "seed": row["seed"],
                    "operator": operator,
                    "baseline": baseline_value,
                    "opt": opt_value,
                }
                mismatches.append(item)
                if operator == "p3":
                    p3_mismatches.append(item)
                else:
                    p1p2_mismatches.append(item)

            if operator != "p3":
                continue

            golden = row["golden"]
            expected_status = STATUS[golden["expected_status"]]
            actual = opt_value
            if actual[0] == 6:
                unsupported_bus += 1
                continue
            match = actual[0] == expected_status and list(actual[2]) == golden["output_bits"]
            if "primitive_witness_result" in golden:
                match = match and actual[4] == golden["primitive_witness_result"]
            if match:
                golden_pass += 1
            else:
                golden_fail += 1

        report = {
            "status": "PASS" if not mismatches and golden_fail == 0 else "FAIL",
            "kind": "candidate-host-reference-check",
            "target_execution": False,
            "opt_flags": args.opt_flags,
            "records": len(rows),
            "p3_records": p3_count,
            "baseline_vs_opt_mismatches": len(mismatches),
            "p3_baseline_vs_opt_mismatches": len(p3_mismatches),
            "p1p2_baseline_vs_opt_mismatches": len(p1p2_mismatches),
            "p3_golden_pass": golden_pass,
            "p3_golden_fail": golden_fail,
            "p3_unsupported_bus_injection": unsupported_bus,
            "host_time_ms_baseline_p3": round(baseline_ns_p3 / 1e6, 3),
            "host_time_ms_opt_p3": round(opt_ns_p3 / 1e6, 3),
            "host_speedup_p3": round(baseline_ns_p3 / opt_ns_p3, 3) if opt_ns_p3 else None,
            "note": "Host reference only; use the official VexRiscv replay for RTL cycles/power.",
            "mismatches": mismatches[:8],
        }
        args.output.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
