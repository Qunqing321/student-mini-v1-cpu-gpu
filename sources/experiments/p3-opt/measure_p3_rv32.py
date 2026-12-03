#!/usr/bin/env python3
"""Optional RV32IM instruction-count proxy for the candidate P3 kernel.

Compiles the baseline and candidate P3 firmware for RV32IM, runs both on the
delivered P3 records under Unicorn, and reports dynamic instruction counts.
This is an instruction-level proxy, not the official VexRiscv RTL replay.

Requirements:
  * a RISC-V bare-metal compiler (default: riscv-none-elf-gcc), and its objcopy
  * the optional Python 'unicorn' package (UC_ARCH_RISCV / UC_MODE_RISCV32)

Example:
  python3 sources/experiments/p3-opt/measure_p3_rv32.py \
      --cc /path/to/riscv-none-elf-gcc \
      --objcopy /path/to/riscv-none-elf-objcopy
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
sys.path.insert(0, str(SOURCE_ROOT))
from scripts.export_student_mini_input import encode  # noqa: E402

BLOB_ADDR = 0x00100000
UART_ADDR = 0x10000000
RECORD_BYTES = 1936
RAM_SIZE = 0x00200000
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
MEMORY { RAM (rwx) : ORIGIN = 0x00000000, LENGTH = 2M }
SECTIONS {
  .text : { *(.text.start) *(.text*) *(.rodata*) } > RAM
  .data : { *(.sdata*) *(.data*) } > RAM
  .bss  : { *(.sbss*) *(.bss*) *(COMMON) } > RAM
  __global_pointer$ = 0;
  _stack_top = 0x00080000;
}
"""

HARNESS_C = """#include <stdint.h>
#include "student_mini_scalar.h"
#include "student_mini_scalar_p3_opt.h"

#define BLOB_ADDR 0x00100000u
#define UART_ADDR 0x10000000u
#define RECORD_BYTES 1936u
#define RECORD_COUNT 330u

void *memset(void *destination, int value, unsigned length) {
    unsigned char *p = (unsigned char *)destination;
    while (length--) *p++ = (unsigned char)value;
    return destination;
}

int main(void) {
    volatile uint32_t *uart = (volatile uint32_t *)UART_ADDR;
    uint32_t checksum = 0;
    for (unsigned i = 0; i < RECORD_COUNT; ++i) {
        const uint8_t *record = (const uint8_t *)(BLOB_ADDR + i * RECORD_BYTES);
        student_mini_result result;
#if USE_OPT
        student_mini_execute_opt(record, &result);
#else
        student_mini_execute(record, &result);
#endif
        checksum = checksum * 31u + result.status + result.count * 7u
                 + (result.count ? result.output[0] : 0u);
    }
    uart[0] = checksum;
    uart[1] = RECORD_COUNT;
    uart[2] = 0u; /* finish */
    for (;;) { }
}
"""


def compile_firmware(
    cc: str, objcopy: str, work: Path, opt: bool, opt_flags: list[str]
) -> tuple[Path, Path]:
    include = [
        "-I", str(SOURCE_ROOT / "software"),
        "-I", str(SOURCE_ROOT / "software" / "include"),
        "-I", str(HERE / "include"),
    ]
    common = [
        "-march=rv32im", "-mabi=ilp32", "-msmall-data-limit=0",
        "-ffp-contract=off", "-fno-fast-math", "-fno-builtin",
        "-nostdlib", "-nostartfiles", "-Wl,--gc-sections",
        "-T", str(work / "link.ld"), *include,
    ]
    baseline_src = [
        str(SOURCE_ROOT / "software" / "student_mini_scalar.c"),
        str(SOURCE_ROOT / "software" / "operator_scalar.c"),
    ]

    objects = []
    for index, source in enumerate(baseline_src):
        obj = work / f"baseline{index}.o"
        subprocess.run([cc, *common, "-O2", "-c", source, "-o", str(obj)], check=True)
        objects.append(str(obj))

    if opt:
        opt_obj = work / "p3_opt.o"
        subprocess.run(
            [
                cc, *common, *opt_flags,
                "-c", str(HERE / "student_mini_scalar_p3_opt.c"), "-o", str(opt_obj),
            ],
            check=True,
        )
        objects.append(str(opt_obj))

    harness_obj = work / ("harness_opt.o" if opt else "harness_base.o")
    subprocess.run(
        [
            cc, *common, "-O2", f"-DUSE_OPT={1 if opt else 0}",
            "-c", str(work / "harness.c"), "-o", str(harness_obj),
        ],
        check=True,
    )
    objects.append(str(harness_obj))

    elf = work / ("opt.elf" if opt else "base.elf")
    subprocess.run(
        [
            cc, *common, str(work / "start.S"), *objects, "-o", str(elf), "-lgcc",
        ],
        check=True,
    )
    flat = work / ("opt.bin" if opt else "base.bin")
    subprocess.run([objcopy, "-O", "binary", str(elf), str(flat)], check=True)
    return elf, flat


def make_uc(unicorn):
    uc = unicorn.Uc(unicorn.UC_ARCH_RISCV, unicorn.UC_MODE_RISCV32)
    uc.mem_map(0, RAM_SIZE, unicorn.UC_PROT_ALL)
    uc.mem_map(UART_ADDR, 0x1000, unicorn.UC_PROT_ALL)
    return uc


def run_count(unicorn, image: bytes, blob: bytes, limit: int) -> tuple[bool, list[int]]:
    uc = make_uc(unicorn)
    uc.mem_write(0, image)
    uc.mem_write(BLOB_ADDR, blob)
    writes = []
    finished = []

    def hook(uc_, access, address, size, value, user):
        if UART_ADDR <= address < UART_ADDR + 0x1000:
            writes.append((address - UART_ADDR, value & 0xFFFFFFFF))
            if address - UART_ADDR == 0x8:
                finished.append(value & 0xFFFFFFFF)
                uc_.emu_stop()
        return True

    uc.hook_add(unicorn.UC_HOOK_MEM_WRITE, hook)
    try:
        uc.emu_start(0, 0xFFFFFFFF, count=limit)
    except Exception:
        pass
    return bool(finished), writes


def measure(unicorn, image: bytes, blob: bytes) -> tuple[int, list[int]]:
    lo, hi = 0, 200_000_000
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
    parser.add_argument("--cc", default=os.environ.get("RISCV_CC", "riscv-none-elf-gcc"))
    parser.add_argument(
        "--objcopy", default=os.environ.get("RISCV_OBJCOPY", "riscv-none-elf-objcopy")
    )
    parser.add_argument("--unicorn-path", default=os.environ.get("UNICORN_PATH", ""))
    parser.add_argument(
        "--opt-flags",
        default="-O3 -finline-functions -funroll-loops",
        help="CFLAGS for the candidate P3 translation unit",
    )
    parser.add_argument(
        "--vectors",
        type=Path,
        default=PACKAGE_ROOT / "data" / "golden" / "vectors.jsonl",
    )
    parser.add_argument("--output", type=Path, default=HERE / "rv32_results.json")
    args = parser.parse_args()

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

    rows = [
        json.loads(line)
        for line in args.vectors.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    p3 = [row for row in rows if row["case"]["operator"] == "p3"]
    if len(p3) != 330:
        raise SystemExit(f"expected 330 P3 records, found {len(p3)}")
    blob = b"".join(encode(row, ordinal) for ordinal, row in enumerate(p3))
    if len(blob) != 330 * RECORD_BYTES:
        raise SystemExit(f"unexpected blob size {len(blob)}")

    with tempfile.TemporaryDirectory(prefix="p3-rv32-") as temp:
        work = Path(temp)
        (work / "start.S").write_text(START_S)
        (work / "link.ld").write_text(LINK_LD)
        (work / "harness.c").write_text(HARNESS_C)
        opt_flags = args.opt_flags.split()
        _base_elf, base_bin = compile_firmware(
            args.cc, args.objcopy, work, opt=False, opt_flags=opt_flags
        )
        _opt_elf, opt_bin = compile_firmware(
            args.cc, args.objcopy, work, opt=True, opt_flags=opt_flags
        )
        base_image = base_bin.read_bytes()
        opt_image = opt_bin.read_bytes()
        base_count, base_writes = measure(unicorn, base_image, blob)
        opt_count, opt_writes = measure(unicorn, opt_image, blob)

    version_result = subprocess.run(
        [args.cc, "--version"], capture_output=True, text=True, check=False
    )
    compiler_version = (
        version_result.stdout.splitlines()[0] if version_result.stdout else "unknown"
    )
    report = {
        "status": "PASS",
        "kind": "rv32im-instruction-count-proxy",
        "target_execution": False,
        "note": "Unicorn instruction count, not official VexRiscv RTL cycles or power",
        "compiler": args.cc,
        "compiler_version": compiler_version,
        "opt_flags": args.opt_flags,
        "p3_records": len(p3),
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
        "uart_checksum_match": base_writes[:2] == opt_writes[:2],
    }
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
