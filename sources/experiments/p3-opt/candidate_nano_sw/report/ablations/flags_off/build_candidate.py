#!/usr/bin/env python3
"""Build the size-constrained candidate BIOS/ROM (no simulation).

This mirrors sources/scripts/run_student_mini_combined_cpu_v2.py, but selects
candidate/bios (combined_mini_bios_v2 with candidate/ vpath sources) instead
of the frozen BIOS package.  It only builds; the replay is a separate step.

Prerequisites (not shipped in this package):
  * VexRiscv_Full_4k.v at sources/build/vexriscv-profiles/ with SHA-256
    1ee38dc4b0f3a2ce08de9df1f8e2bb8fceb628a89adb7f624f38ae44cebe9fcc
  * LiteX/LiteDRAM/Migen at the pinned release
  * a RISC-V bare-metal toolchain and verilator

Usage:
  python3 build_candidate.py --image-dir <selected-native-image> \
      --baseline-input-dir <regenerated inputs> --output <work dir>
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE_ROOT = Path('/mnt/d/student-mini-v1-cpu-gpu/sources')
PACKAGE_ROOT = SOURCE_ROOT.parent
sys.path.insert(0, str(SOURCE_ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image-dir", type=Path, required=True)
    parser.add_argument("--baseline-input-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--record-count", type=int, default=1000)
    parser.add_argument("--bios", choices=("candidate", "baseline"), default="candidate")
    args = parser.parse_args()

    image_dir = args.image_dir.resolve()
    baseline_dir = args.baseline_input_dir.resolve()
    work = args.output.resolve()
    inputs = baseline_dir / "inputs.bin"
    native = image_dir / "image.bin"
    for path in (inputs, native):
        if not path.is_file():
            raise SystemExit(f"missing input: {path}")

    os.cpu_count = lambda: min(2, len(os.sched_getaffinity(0)))
    from litex.soc.integration.builder import Builder
    from integration.litex.soc import build_soc

    candidate_bios = HERE / "bios" if args.bios == "candidate" else SOURCE_ROOT / "integration" / "litex" / "combined_mini_bios_v2"
    original = Builder.add_software_package

    def add_package(self, name, *a, **kw):
        if name == "bios":
            return original(self, name, str(candidate_bios))
        return original(self, name, *a, **kw)

    Builder.add_software_package = add_package

    os.environ.update(
        COURSE_ROOT=str(SOURCE_ROOT),
        COURSE_NATIVE_IMAGE_DIR=str(image_dir),
        COURSE_MINI_BASELINE_RECORD_COUNT=str(args.record_count),
        COURSE_NATIVE_BASE_OFFSET=str(inputs.stat().st_size),
    )

    work.mkdir(parents=True, exist_ok=True)
    loader = work / "loader.bin"
    blob = inputs.read_bytes() + native.read_bytes()
    loader.write_bytes(blob + bytes((-len(blob)) % 1936))
    if loader.stat().st_size % 1936:
        raise SystemExit("loader container is not 1936-byte aligned")

    build_soc(
        output_dir=work / "soc",
        run=False,
        cpu_b0=True,
        control_smoke=True,
        cpu_variant="full",
        student_mini_image=loader,
        student_mini_count=loader.stat().st_size // 1936,
    )

    report = {
        "status": "BUILT",
        "target_execution": False,
        "note": "BIOS/ROM built; official replay and power are separate steps",
        "work": str(work),
        "loader_bytes": loader.stat().st_size,
        "records": args.record_count,
    }
    (work / "candidate-build.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
