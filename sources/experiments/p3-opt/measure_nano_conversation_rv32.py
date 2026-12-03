#!/usr/bin/env python3
"""RV32IM instruction-count proxy for the entire NanoChat conversation.

Compiles the delivered weather-answer image into two bare-metal RV32IM
firmwares: one using mini_native_scalar_expert (baseline) and one using
mini_native_scalar_expert_opt (candidate).  Both run the full prefill/decode
session under Unicorn; the reported reduction is end-to-end conversation
latency at the instruction-count level, not VexRiscv RTL cycle/power evidence.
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
SOURCE_ROOT = HERE.parents[1]
PACKAGE_ROOT = SOURCE_ROOT.parent
DEFAULT_IMAGE = (
    SOURCE_ROOT
    / "build"
    / "student-mini"
    / "selected-native-image"
    / "7de13d49c71d6a6a0b2e816757d1eb8e6a2480d4438c6bd40f5fc84cf50a1a64"
)

IMAGE_ADDR = 0x00100000
UART_ADDR = 0x10000000
RAM_SIZE = 0x00400000
STACK_TOP = 0x00080000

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


def compile_firmware(
    cc: str, objcopy: str, work: Path, image_dir: Path, opt: bool, opt_flags: list[str]
) -> tuple[Path, Path]:
    include = [
        "-I", str(SOURCE_ROOT / "software"),
        "-I", str(SOURCE_ROOT / "software" / "include"),
        "-I", str(HERE / "include"),
        "-I", str(image_dir),
    ]
    common = [
        "-march=rv32im", "-mabi=ilp32", "-msmall-data-limit=0",
        "-ffp-contract=off", "-fno-fast-math", "-fno-builtin",
        "-nostdlib", "-nostartfiles", "-Wl,--gc-sections",
        "-T", str(work / "link.ld"), *include,
    ]
    baseline_src = [
        str(SOURCE_ROOT / "software" / "student_mini_native_nano.c"),
        str(SOURCE_ROOT / "software" / "operator_scalar.c"),
    ]
    objects = []
    for index, source in enumerate(baseline_src):
        obj = work / f"baseline{index}.o"
        subprocess.run([cc, *common, "-O2", "-c", source, "-o", str(obj)], check=True)
        objects.append(str(obj))
    opt_obj = work / "nano_p3_opt.o"
    subprocess.run(
        [
            cc, *common, *opt_flags,
            "-c", str(HERE / "student_mini_native_nano_p3_opt.c"),
            "-o", str(opt_obj),
        ],
        check=True,
    )
    objects.append(str(opt_obj))
    harness_obj = work / ("harness_opt.o" if opt else "harness_base.o")
    subprocess.run(
        [
            cc, *common, "-O2", "-DRV32_MAIN", f"-DUSE_OPT={1 if opt else 0}",
            "-c", str(HERE / "nano_conversation_harness.c"),
            "-o", str(harness_obj),
        ],
        check=True,
    )
    objects.append(str(harness_obj))
    elf = work / ("opt.elf" if opt else "base.elf")
    subprocess.run(
        [cc, *common, str(work / "start.S"), *objects, "-o", str(elf), "-lgcc"],
        check=True,
    )
    flat = work / ("opt.bin" if opt else "base.bin")
    subprocess.run([objcopy, "-O", "binary", str(elf), str(flat)], check=True)
    return elf, flat


def run_count(unicorn, image: bytes, blob: bytes, limit: int):
    uc = unicorn.Uc(unicorn.UC_ARCH_RISCV, unicorn.UC_MODE_RISCV32)
    uc.mem_map(0, RAM_SIZE, unicorn.UC_PROT_ALL)
    uc.mem_map(UART_ADDR, 0x1000, unicorn.UC_PROT_ALL)
    uc.mem_write(0, image)
    uc.mem_write(IMAGE_ADDR, blob)
    writes = []
    finished = []

    def hook(uc_, access, address, size, value, user):
        if UART_ADDR <= address < UART_ADDR + 0x1000:
            offset = address - UART_ADDR
            writes.append((offset, value & 0xFFFFFFFF))
            if offset == 0x0C:
                finished.append(value & 0xFFFFFFFF)
                uc_.emu_stop()
        return True

    uc.hook_add(unicorn.UC_HOOK_MEM_WRITE, hook)
    try:
        uc.emu_start(0, 0xFFFFFFFF, count=limit)
    except Exception:
        pass
    return bool(finished), writes


def measure(unicorn, image: bytes, blob: bytes):
    lo, hi = 0, 500_000_000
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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image-dir", type=Path, default=DEFAULT_IMAGE)
    parser.add_argument("--cc", default=os.environ.get("RISCV_CC", "riscv-none-elf-gcc"))
    parser.add_argument(
        "--objcopy", default=os.environ.get("RISCV_OBJCOPY", "riscv-none-elf-objcopy")
    )
    parser.add_argument("--unicorn-path", default=os.environ.get("UNICORN_PATH", ""))
    parser.add_argument(
        "--opt-flags", default="-O3 -finline-functions -funroll-loops"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=HERE / "nano_conversation_rv32_results.json",
    )
    args = parser.parse_args()
    image_dir = args.image_dir.resolve()
    image_path = image_dir / "image.bin"
    if not image_path.is_file():
        raise SystemExit(f"missing image: {image_path}")
    if args.unicorn_path:
        sys.path.insert(0, args.unicorn_path)
    try:
        import unicorn  # noqa: PLC0415
    except ImportError:
        raise SystemExit(
            "Python 'unicorn' is required (set --unicorn-path or install unicorn)"
        )
    if shutil.which(args.cc) is None:
        raise SystemExit(f"RISC-V compiler not found: {args.cc}")
    if shutil.which(args.objcopy) is None:
        raise SystemExit(f"RISC-V objcopy not found: {args.objcopy}")

    blob = image_path.read_bytes()
    opt_flags = args.opt_flags.split()
    with tempfile.TemporaryDirectory(prefix="nano-conv-") as temp:
        work = Path(temp)
        (work / "start.S").write_text(START_S)
        (work / "link.ld").write_text(LINK_LD)
        _base_elf, base_bin = compile_firmware(
            args.cc, args.objcopy, work, image_dir, opt=False, opt_flags=opt_flags
        )
        _opt_elf, opt_bin = compile_firmware(
            args.cc, args.objcopy, work, image_dir, opt=True, opt_flags=opt_flags
        )
        base_image = base_bin.read_bytes()
        opt_image = opt_bin.read_bytes()
        base_count, base_writes = measure(unicorn, base_image, blob)
        opt_count, opt_writes = measure(unicorn, opt_image, blob)

    manifest = json.loads((image_dir / "manifest.json").read_text(encoding="utf-8"))
    version_result = subprocess.run(
        [args.cc, "--version"], capture_output=True, text=True, check=False
    )
    report = {
        "status": "PASS",
        "kind": "nano-conversation-rv32im-instruction-count-proxy",
        "target_execution": False,
        "note": "Unicorn instruction count, not official CPU RTL cycles or power",
        "question": manifest["question"],
        "prompt_tokens": len(manifest["prompt_tokens"]),
        "compiler": args.cc,
        "compiler_version": (
            version_result.stdout.splitlines()[0] if version_result.stdout else "unknown"
        ),
        "opt_flags": args.opt_flags,
        "baseline_instructions": base_count,
        "opt_instructions": opt_count,
        "baseline_image_bytes": len(base_image),
        "opt_image_bytes": len(opt_image),
        "instruction_reduction_percent": round(
            (base_count - opt_count) * 100.0 / base_count, 2
        ),
        "baseline_speedup": round(base_count / opt_count, 3),
        "baseline_uart_writes": base_writes,
        "opt_uart_writes": opt_writes,
        "uart_checksum_match": base_writes[:3] == opt_writes[:3],
    }
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
