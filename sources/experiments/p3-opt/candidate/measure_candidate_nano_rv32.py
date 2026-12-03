#!/usr/bin/env python3
"""RV32IM instruction-count proxy for the whole NanoChat conversation.

Baseline : software/student_mini_native_nano.c + software/operator_scalar.c
Candidate: candidate/vpath/student_mini_native_nano.c + candidate/vpath/operator_scalar.c

Both run the delivered chat image end to end under Unicorn.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
P3OPT = HERE.parent
SOURCE_ROOT = P3OPT.parents[1]
PACKAGE_ROOT = SOURCE_ROOT.parent
DEFAULT_IMAGE = (SOURCE_ROOT / "build" / "student-mini" / "selected-native-image"
                 / "7de13d49c71d6a6a0b2e816757d1eb8e6a2480d4438c6bd40f5fc84cf50a1a64")

IMAGE_ADDR = 0x00100000
UART_ADDR = 0x10000000
RAM_SIZE = 0x00400000

START_S = """.section .text.start
.globl _start
_start:
    .option push
    .option norelax
    la gp, __global_pointer$
    .option pop
    la sp, _stack_top
    call main
1:  j 1b
"""

LINK_LD = """OUTPUT_ARCH(riscv)
ENTRY(_start)
MEMORY { RAM (rwx) : ORIGIN = 0x00000000, LENGTH = 4M }
SECTIONS {
  .text : { *(.text.start) *(.text*) *(.rodata*) } > RAM
  .data : { *(.sdata*) *(.data*) } > RAM
  .bss  : { *(.sbss*) *(.bss*) *(COMMON) } > RAM
  __global_pointer$ = 0;
  _stack_top = 0x00080000;
}
"""


def compile_firmware(cc, objcopy, work, image_dir, sources, defs, tag):
    include = [
        "-I", str(SOURCE_ROOT / "software"),
        "-I", str(SOURCE_ROOT / "software" / "include"),
        "-I", str(image_dir),
    ]
    common = ["-march=rv32im", "-mabi=ilp32", "-msmall-data-limit=0",
              "-ffp-contract=off", "-fno-fast-math", "-fno-builtin",
              "-nostdlib", "-nostartfiles", "-Wl,--gc-sections",
              "-T", str(work / "link.ld"), *include]
    objects = []
    for index, source in enumerate(sources):
        obj = work / f"{tag}{index}.o"
        subprocess.run([cc, *common, "-Os", *defs, "-c", str(source), "-o", str(obj)], check=True)
        objects.append(str(obj))
    harness = work / f"{tag}_harness.o"
    subprocess.run([cc, *common, "-Os", "-DRV32_MAIN", "-c", str(HERE / "nano_harness.c"), "-o", str(harness)], check=True)
    objects.append(str(harness))
    elf = work / f"{tag}.elf"
    subprocess.run([cc, *common, str(work / "start.S"), *objects, "-o", str(elf), "-lgcc"], check=True)
    flat = work / f"{tag}.bin"
    subprocess.run([objcopy, "-O", "binary", str(elf), str(flat)], check=True)
    return flat


def run_count(unicorn, image, blob, limit):
    uc = unicorn.Uc(unicorn.UC_ARCH_RISCV, unicorn.UC_MODE_RISCV32)
    uc.mem_map(0, RAM_SIZE, unicorn.UC_PROT_ALL)
    uc.mem_map(UART_ADDR, 0x1000, unicorn.UC_PROT_ALL)
    uc.mem_write(0, image)
    uc.mem_write(IMAGE_ADDR, blob)
    writes, finished = [], []

    def hook(uc_, access, address, size, value, user):
        if UART_ADDR <= address < UART_ADDR + 0x1000:
            writes.append((address - UART_ADDR, value & 0xFFFFFFFF))
            if address - UART_ADDR == 0xC:
                finished.append(value & 0xFFFFFFFF)
                uc_.emu_stop()
        return True

    uc.hook_add(unicorn.UC_HOOK_MEM_WRITE, hook)
    try:
        uc.emu_start(0, 0xFFFFFFFF, count=limit)
    except Exception:
        pass
    return bool(finished), writes


def measure(unicorn, image, blob):
    lo, hi = 0, 400_000_000
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        finished, _ = run_count(unicorn, image, blob, mid)
        if finished:
            hi = mid
        else:
            lo = mid
    finished, writes = run_count(unicorn, image, blob, hi)
    if not finished:
        raise RuntimeError("firmware did not finish")
    return hi, writes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cc", default=os.environ.get("RISCV_CC", "riscv-none-elf-gcc"))
    parser.add_argument("--objcopy", default=os.environ.get("RISCV_OBJCOPY", "riscv-none-elf-objcopy"))
    parser.add_argument("--unicorn-path", default=os.environ.get("UNICORN_PATH", ""))
    parser.add_argument("--image-dir", type=Path, default=DEFAULT_IMAGE)
    parser.add_argument("--output", type=Path, default=HERE / "nano_candidate_rv32.json")
    args = parser.parse_args()

    if args.unicorn_path:
        sys.path.insert(0, args.unicorn_path)
    import unicorn  # noqa: PLC0415

    image_dir = args.image_dir.resolve()
    blob = (image_dir / "image.bin").read_bytes()
    baseline_src = [SOURCE_ROOT / "software" / "student_mini_native_nano.c",
                    SOURCE_ROOT / "software" / "operator_scalar.c"]
    candidate_src = [HERE / "vpath" / "student_mini_native_nano.c",
                     HERE / "vpath" / "operator_scalar.c"]
    defs = ["-DNANO_LIB_Q5=1", "-DNANO_LIB_Q22=0"]

    with tempfile.TemporaryDirectory(prefix="nano-cand-rv32-") as temp:
        work = Path(temp)
        (work / "start.S").write_text(START_S)
        (work / "link.ld").write_text(LINK_LD)
        base_bin = compile_firmware(args.cc, args.objcopy, work, image_dir, baseline_src, [], "base")
        cand_bin = compile_firmware(args.cc, args.objcopy, work, image_dir, candidate_src, defs, "cand")
        base_image = base_bin.read_bytes()
        cand_image = cand_bin.read_bytes()
        base_count, base_writes = measure(unicorn, base_image, blob)
        cand_count, cand_writes = measure(unicorn, cand_image, blob)

    manifest = json.loads((image_dir / "manifest.json").read_text(encoding="utf-8"))
    report = {
        "status": "PASS" if base_writes[:3] == cand_writes[:3] else "FAIL",
        "kind": "nano-conversation-rv32im-instruction-count-proxy",
        "target_execution": False,
        "note": "Unicorn instruction count, not official CPU RTL cycles or power",
        "image": str(image_dir / "image.bin"),
        "question": manifest.get("question"),
        "baseline_instructions": base_count,
        "candidate_instructions": cand_count,
        "baseline_image_bytes": len(base_image),
        "candidate_image_bytes": len(cand_image),
        "instruction_reduction_percent": round((base_count - cand_count) * 100.0 / base_count, 2),
        "baseline_speedup": round(base_count / cand_count, 3),
        "baseline_uart_writes": base_writes,
        "candidate_uart_writes": cand_writes,
        "uart_checksum_match": base_writes[:3] == cand_writes[:3],
    }
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
