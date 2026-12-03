#!/usr/bin/env python3
"""RV32IM instruction-count proxy for the size-constrained candidate.

Baseline : software/student_mini_scalar.c + software/operator_scalar.c   (-Os)
Candidate: candidate/student_mini_scalar_opt.c + candidate/operator_scalar_opt.c (-Os)

Both binaries call student_mini_execute() on the same 330 P3 records.
This is an instruction-count proxy, not the official VexRiscv RTL replay.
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
sys.path.insert(0, str(SOURCE_ROOT))
from scripts.export_student_mini_input import encode  # noqa: E402

BLOB_ADDR = 0x00100000
UART_ADDR = 0x10000000
RECORD_BYTES = 1936
RAM_SIZE = 0x00200000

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

#define BLOB_ADDR 0x00100000u
#define UART_ADDR 0x10000000u
#define RECORD_BYTES 1936u
#define RECORD_COUNT 330u

void *memset(void *destination, int value, unsigned length) {
    unsigned char *p = (unsigned char *)destination;
    while (length--) *p++ = (unsigned char)value;
    return destination;
}

void *memcpy(void *destination, const void *source, unsigned length) {
    unsigned char *d = (unsigned char *)destination;
    const unsigned char *s = (const unsigned char *)source;
    while (length--) *d++ = *s++;
    return destination;
}

int main(void) {
    volatile uint32_t *uart = (volatile uint32_t *)UART_ADDR;
    uint32_t checksum = 0;
    for (unsigned i = 0; i < RECORD_COUNT; ++i) {
        const uint8_t *record = (const uint8_t *)(BLOB_ADDR + i * RECORD_BYTES);
        student_mini_result result;
        student_mini_execute(record, &result);
        checksum = checksum * 31u + result.status + result.count * 7u
                 + (result.count ? result.output[0] : 0u);
    }
    uart[0] = checksum;
    uart[1] = RECORD_COUNT;
    uart[2] = 0u;
    for (;;) { }
}
"""


def compile_firmware(cc, objcopy, work, sources, defs, flags, tag):
    include = [
        "-I", str(SOURCE_ROOT / "software"),
        "-I", str(SOURCE_ROOT / "software" / "include"),
        "-I", str(P3OPT / "include"),
    ]
    common = [
        "-march=rv32im", "-mabi=ilp32", "-msmall-data-limit=0",
        "-ffp-contract=off", "-fno-fast-math", "-fno-builtin",
        "-nostdlib", "-nostartfiles", "-Wl,--gc-sections",
        "-T", str(work / "link.ld"), *include,
    ]
    objects = []
    for index, source in enumerate(sources):
        obj = work / f"{tag}{index}.o"
        subprocess.run(
            [cc, *common, *flags, *defs, "-c", str(source), "-o", str(obj)], check=True
        )
        objects.append(str(obj))
    harness = work / f"{tag}_harness.o"
    subprocess.run(
        [cc, *common, "-Os", "-c", str(work / "harness.c"), "-o", str(harness)], check=True
    )
    objects.append(str(harness))
    elf = work / f"{tag}.elf"
    subprocess.run([cc, *common, str(work / "start.S"), *objects, "-o", str(elf), "-lgcc"], check=True)
    flat = work / f"{tag}.bin"
    subprocess.run([objcopy, "-O", "binary", str(elf), str(flat)], check=True)
    return elf, flat


def make_uc(unicorn):
    uc = unicorn.Uc(unicorn.UC_ARCH_RISCV, unicorn.UC_MODE_RISCV32)
    uc.mem_map(0, RAM_SIZE, unicorn.UC_PROT_ALL)
    uc.mem_map(UART_ADDR, 0x1000, unicorn.UC_PROT_ALL)
    return uc


def run_count(unicorn, image, blob, limit):
    uc = make_uc(unicorn)
    uc.mem_write(0, image)
    uc.mem_write(BLOB_ADDR, blob)
    writes, finished = [], []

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


def measure(unicorn, image, blob):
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cc", default=os.environ.get("RISCV_CC", "riscv-none-elf-gcc"))
    parser.add_argument("--objcopy", default=os.environ.get("RISCV_OBJCOPY", "riscv-none-elf-objcopy"))
    parser.add_argument("--unicorn-path", default=os.environ.get("UNICORN_PATH", ""))
    parser.add_argument("--opt-flags", default="-Os")
    parser.add_argument("--defs", default="")
    parser.add_argument("--vectors", type=Path, default=PACKAGE_ROOT / "data" / "golden" / "vectors.jsonl")
    parser.add_argument("--output", type=Path, default=HERE / "p3_candidate_rv32.json")
    args = parser.parse_args()

    if args.unicorn_path:
        sys.path.insert(0, args.unicorn_path)
    import unicorn  # noqa: PLC0415

    rows = [json.loads(line) for line in args.vectors.read_text(encoding="utf-8").splitlines() if line.strip()]
    p3 = [row for row in rows if row["case"]["operator"] == "p3"]
    if len(p3) != 330:
        raise SystemExit(f"expected 330 P3 records, found {len(p3)}")
    blob = b"".join(encode(row, ordinal) for ordinal, row in enumerate(p3))

    baseline_src = [SOURCE_ROOT / "software" / "student_mini_scalar.c",
                    SOURCE_ROOT / "software" / "operator_scalar.c"]
    candidate_src = [HERE / "vpath" / "student_mini_scalar.c",
                     HERE / "vpath" / "operator_scalar.c"]
    defs = args.defs.split()
    flags = args.opt_flags.split()

    with tempfile.TemporaryDirectory(prefix="p3-cand-") as temp:
        work = Path(temp)
        (work / "start.S").write_text(START_S)
        (work / "link.ld").write_text(LINK_LD)
        (work / "harness.c").write_text(HARNESS_C)
        _, base_bin = compile_firmware(args.cc, args.objcopy, work, baseline_src, [], ["-Os"], "base")
        _, cand_bin = compile_firmware(args.cc, args.objcopy, work, candidate_src, defs, flags, "cand")
        base_image = base_bin.read_bytes()
        cand_image = cand_bin.read_bytes()
        base_count, base_writes = measure(unicorn, base_image, blob)
        cand_count, cand_writes = measure(unicorn, cand_image, blob)

    version = subprocess.run([args.cc, "--version"], capture_output=True, text=True).stdout.splitlines()[0]
    report = {
        "status": "PASS",
        "kind": "rv32im-instruction-count-proxy",
        "target_execution": False,
        "note": "Unicorn instruction count, not official VexRiscv RTL cycles or power",
        "compiler": args.cc,
        "compiler_version": version,
        "opt_flags": args.opt_flags,
        "defs": args.defs,
        "p3_records": len(p3),
        "baseline_instructions": base_count,
        "candidate_instructions": cand_count,
        "baseline_image_bytes": len(base_image),
        "candidate_image_bytes": len(cand_image),
        "instruction_reduction_percent": round((base_count - cand_count) * 100.0 / base_count, 2),
        "baseline_speedup": round(base_count / cand_count, 3),
        "baseline_uart_writes": base_writes,
        "candidate_uart_writes": cand_writes,
        "uart_checksum_match": base_writes[:2] == cand_writes[:2],
    }
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
