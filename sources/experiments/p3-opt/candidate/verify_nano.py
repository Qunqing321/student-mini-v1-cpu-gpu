#!/usr/bin/env python3
"""Host bit-exact check for the size-constrained candidate NanoChat expert.

Compiles the candidate Nano runtime (vpath/student_mini_native_nano.c) plus
the candidate operator library and runs the delivered chat image(s).  The
generated tokens must equal the recorded baseline tokens from
../nano_conversation_results.json and ../nano_sqrt_results.json.

Host reference only: not VexRiscv RTL evidence.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
P3OPT = HERE.parent
SOURCE_ROOT = P3OPT.parents[1]
PACKAGE_ROOT = SOURCE_ROOT.parent

WEATHER_IMAGE = (SOURCE_ROOT / "build" / "student-mini" / "selected-native-image"
                 / "7de13d49c71d6a6a0b2e816757d1eb8e6a2480d4438c6bd40f5fc84cf50a1a64")


def tokens_from_line(lines):
    for line in lines:
        m = re.search(r"tokens=([\d,]+)", line)
        if m:
            return [int(x) for x in m.group(1).split(",") if x]
    return None


def run_image(cc, work, image_dir):
    include = [
        "-I", str(SOURCE_ROOT / "software"),
        "-I", str(SOURCE_ROOT / "software" / "include"),
        "-I", str(image_dir),
    ]
    common = [cc, "-std=c11", "-ffp-contract=off", "-fno-fast-math", "-fno-builtin", *include]
    objects = []
    for name, defs in (("nano", ["-DNANO_LIB_Q5=1", "-DNANO_LIB_Q22=0"]), ("ops", [])):
        src = HERE / "vpath" / ("student_mini_native_nano.c" if name == "nano" else "operator_scalar.c")
        obj = work / f"{name}.o"
        subprocess.run([*common, "-Os", *defs, "-c", str(src), "-o", str(obj)], check=True)
        objects.append(str(obj))
    harness = work / "harness.o"
    subprocess.run([*common, "-O2", "-DHOST_MAIN", "-c", str(HERE / "nano_harness.c"), "-o", str(harness)], check=True)
    exe = work / "nano_host"
    subprocess.run([*common, *objects, str(harness), "-o", str(exe)], check=True)
    proc = subprocess.run([str(exe), str(image_dir / "image.bin")], capture_output=True, text=True)
    return proc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cc", default=os.environ.get("CC", "gcc"))
    parser.add_argument("--output", type=Path, default=HERE / "nano_host_results.json")
    parser.add_argument("--api", type=Path, default=WEATHER_IMAGE)
    parser.add_argument("--sqrt", type=Path, default=Path("/mnt/c/Users/gg060/AppData/Local/Temp/opencode/gpu_nano"))
    args = parser.parse_args()
    if shutil.which(args.cc) is None:
        raise SystemExit(f"C compiler not found: {args.cc}")

    cases = []
    for name, image_dir, record in (
        ("weather", args.api, P3OPT / "nano_conversation_results.json"),
        ("sqrt", args.sqrt, P3OPT / "nano_sqrt_results.json"),
    ):
        if not (image_dir / "image.bin").is_file() or not record.is_file():
            continue
        with tempfile.TemporaryDirectory(prefix="nano-cand-") as temp:
            proc = run_image(args.cc, Path(temp), image_dir)
        recorded = json.loads(record.read_text(encoding="utf-8"))
        expected = tokens_from_line(recorded.get("stdout", []))
        actual = tokens_from_line(proc.stdout.splitlines())
        cases.append({
            "case": name,
            "image": str(image_dir),
            "expected_tokens": expected,
            "actual_tokens": actual,
            "stdout": proc.stdout.strip().splitlines(),
            "stderr": proc.stderr.strip(),
            "match": proc.returncode == 0 and expected == actual,
        })

    report = {
        "status": "PASS" if cases and all(c["match"] for c in cases) else "FAIL",
        "kind": "nano-candidate-host-reference-check",
        "target_execution": False,
        "cases": cases,
        "note": "Host reference only; use the official CPU RTL Nano replay for target cycles/power.",
    }
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
