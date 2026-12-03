#!/usr/bin/env python3
"""Host bit-exact check for the NanoChat candidate P3 expert.

Runs the delivered weather-answer image through the baseline Nano runtime and
through a backend that uses mini_native_scalar_expert_opt().  The two complete
mini_native_result structures must match byte-for-byte.

This is a host reference check, not VexRiscv RTL evidence.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE_ROOT = HERE.parents[1]
PACKAGE_ROOT = SOURCE_ROOT.parent
DEFAULT_IMAGE = (
    SOURCE_ROOT
    / "build"
    / "student-mini"
    / "selected-native-image"
    / "7de13d49c71d6a6a0b2e816757d1eb8e6a2480d4438c6bd40f5fc84cf50a1a64"
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image-dir", type=Path, default=DEFAULT_IMAGE)
    parser.add_argument("--cc", default="gcc")
    parser.add_argument(
        "--opt-flags",
        default="-O3 -finline-functions -funroll-loops",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=HERE / "nano_conversation_results.json",
    )
    args = parser.parse_args()
    image_dir = args.image_dir.resolve()
    image = image_dir / "image.bin"
    if not image.is_file():
        raise SystemExit(f"missing image: {image}")
    if shutil.which(args.cc) is None:
        raise SystemExit(f"C compiler not found: {args.cc}")

    include = [
        "-I", str(SOURCE_ROOT / "software"),
        "-I", str(SOURCE_ROOT / "software" / "include"),
        "-I", str(HERE / "include"),
        "-I", str(image_dir),
    ]
    common = [
        args.cc, "-std=c11", "-ffp-contract=off", "-fno-fast-math",
        "-fno-builtin", *include,
    ]
    baseline_src = [
        str(SOURCE_ROOT / "software" / "student_mini_native_nano.c"),
        str(SOURCE_ROOT / "software" / "operator_scalar.c"),
    ]
    with tempfile.TemporaryDirectory(prefix="nano-p3-") as temp:
        work = Path(temp)
        objects = []
        for index, source in enumerate(baseline_src):
            obj = work / f"baseline{index}.o"
            subprocess.run(
                [*common, "-O2", "-c", source, "-o", str(obj)], check=True
            )
            objects.append(str(obj))
        opt_obj = work / "nano_p3_opt.o"
        subprocess.run(
            [
                *common, *args.opt_flags.split(),
                "-c", str(HERE / "student_mini_native_nano_p3_opt.c"),
                "-o", str(opt_obj),
            ],
            check=True,
        )
        harness_obj = work / "harness.o"
        subprocess.run(
            [
                *common, "-O2", "-DHOST_MAIN",
                "-c", str(HERE / "nano_conversation_harness.c"),
                "-o", str(harness_obj),
            ],
            check=True,
        )
        executable = work / "nano_host"
        subprocess.run(
            [*common, *objects, str(opt_obj), str(harness_obj), "-o", str(executable)],
            check=True,
        )
        result = subprocess.run(
            [str(executable), str(image)],
            capture_output=True,
            text=True,
        )
    report = {
        "status": "PASS" if result.returncode == 0 else "FAIL",
        "kind": "nano-conversation-host-reference-check",
        "target_execution": False,
        "image": str(image),
        "question": json.loads((image_dir / "manifest.json").read_text(encoding="utf-8"))["question"],
        "opt_flags": args.opt_flags,
        "stdout": result.stdout.strip().splitlines(),
        "stderr": result.stderr.strip(),
        "note": "Host reference only; use the official CPU RTL Nano replay for target cycles/power.",
    }
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
