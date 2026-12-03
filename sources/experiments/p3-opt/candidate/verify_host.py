#!/usr/bin/env python3
"""Host bit-exact check for the size-constrained merged candidate.

Builds the frozen baseline (software/) and the candidate sources
(candidate/) as separate shared libraries, replays every delivered vector
through both, and checks the P3 golden.

Host reference only: not VexRiscv RTL evidence.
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
SOURCE_ROOT = HERE.parents[2]
PACKAGE_ROOT = SOURCE_ROOT.parent
sys.path.insert(0, str(SOURCE_ROOT))
from scripts.export_student_mini_input import encode  # noqa: E402

STATUS = {
    "OK": 0,
    "BAD_DESCRIPTOR": 1,
    "BAD_LENGTH": 2,
    "BAD_PAGE": 3,
    "NUMERIC_ERROR": 4,
    "BUS_ERROR": 5,
}


class Result(ctypes.Structure):
    _fields_ = [
        ("status", ctypes.c_uint32),
        ("count", ctypes.c_uint32),
        ("selected_count", ctypes.c_uint32),
        ("output", ctypes.c_uint16 * 32),
        ("selected", ctypes.c_uint8 * 8),
        ("primitive", ctypes.c_int32),
    ]


def build(cc, work, sources, defs, tag, entry="student_mini_execute"):
    include = [
        "-I", str(SOURCE_ROOT / "software"),
        "-I", str(SOURCE_ROOT / "software" / "include"),
    ]
    common = [cc, "-std=c11", "-fPIC", "-ffp-contract=off", "-fno-fast-math", *include]
    objects = []
    for index, source in enumerate(sources):
        obj = work / f"{tag}{index}.o"
        subprocess.run(
            [*common, "-Os", *defs, f"-D{entry}=entry_{tag}", "-c", str(source), "-o", str(obj)],
            check=True,
        )
        objects.append(str(obj))
    library = work / f"{tag}.so"
    subprocess.run([*common, "-shared", *objects, "-o", str(library)], check=True)
    return library


def bind(path, symbol):
    lib = ctypes.CDLL(str(path))
    fn = getattr(lib, symbol)
    fn.argtypes = [ctypes.c_void_p, ctypes.POINTER(Result)]
    fn.restype = None
    return lib, fn


def run(fn, record):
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vectors", type=Path, default=PACKAGE_ROOT / "data" / "golden" / "vectors.jsonl")
    parser.add_argument("--output", type=Path, default=HERE / "host_results.json")
    parser.add_argument("--cc", default=os.environ.get("CC", "gcc"))
    parser.add_argument("--defs", default="-DP3_UNROLL=4 -DP3_SPLIT_GATE_UP=0 -DP3_LIB_Q5=0 -DP3_LIB_Q22=1")
    args = parser.parse_args()

    if shutil.which(args.cc) is None:
        raise SystemExit(f"C compiler not found: {args.cc}")

    rows = [json.loads(l) for l in args.vectors.read_text(encoding="utf-8").splitlines() if l.strip()]
    baseline_src = [SOURCE_ROOT / "software" / "student_mini_scalar.c",
                    SOURCE_ROOT / "software" / "operator_scalar.c"]
    candidate_src = [HERE / "vpath" / "student_mini_scalar.c",
                     HERE / "vpath" / "operator_scalar.c"]

    with tempfile.TemporaryDirectory(prefix="p3-cand-host-") as temp:
        work = Path(temp)
        base_lib = build(args.cc, work, baseline_src, [], "base")
        cand_lib = build(args.cc, work, candidate_src, args.defs.split(), "cand")
        _b, base_fn = bind(base_lib, "entry_base")
        _c, cand_fn = bind(cand_lib, "entry_cand")

        mismatches, p3_mismatch, p1p2_mismatch = [], 0, 0
        golden_pass = golden_fail = unsupported = 0
        p3_count = 0
        base_ns = cand_ns = 0
        for ordinal, row in enumerate(rows):
            record = encode(row, ordinal)
            bvalue, bns = run(base_fn, record)
            cvalue, cns = run(cand_fn, record)
            op = row["case"]["operator"]
            if op == "p3":
                p3_count += 1
                base_ns += bns
                cand_ns += cns
            if bvalue != cvalue:
                item = {"case": row["case"]["id"], "seed": row["seed"], "operator": op,
                        "baseline": repr(bvalue), "candidate": repr(cvalue)}
                mismatches.append(item)
                if op == "p3":
                    p3_mismatch += 1
                else:
                    p1p2_mismatch += 1
            if op != "p3":
                continue
            golden = row["golden"]
            expected = STATUS[golden["expected_status"]]
            if cvalue[0] == 6:
                unsupported += 1
                continue
            ok = cvalue[0] == expected and list(cvalue[2]) == golden["output_bits"]
            if "primitive_witness_result" in golden:
                ok = ok and cvalue[4] == golden["primitive_witness_result"]
            golden_pass += ok
            golden_fail += not ok

    report = {
        "status": "PASS" if not mismatches and golden_fail == 0 else "FAIL",
        "kind": "candidate-host-reference-check",
        "target_execution": False,
        "defs": args.defs,
        "records": len(rows),
        "p3_records": p3_count,
        "baseline_vs_candidate_mismatches": len(mismatches),
        "p3_baseline_vs_candidate_mismatches": p3_mismatch,
        "p1p2_baseline_vs_candidate_mismatches": p1p2_mismatch,
        "p3_golden_pass": golden_pass,
        "p3_golden_fail": golden_fail,
        "p3_unsupported_bus_injection": unsupported,
        "host_time_ms_baseline_p3": round(base_ns / 1e6, 3),
        "host_time_ms_candidate_p3": round(cand_ns / 1e6, 3),
        "host_speedup_p3": round(base_ns / cand_ns, 3) if cand_ns else None,
        "note": "Host reference only; use the official VexRiscv replay for RTL cycles/power.",
        "mismatches": mismatches[:8],
    }
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
