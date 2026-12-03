# CPU P3 candidate optimization (items 1–6)

> **Deliverable candidate:** `candidate/` holds the ROM-compatible version.
> The frozen CPU ROM hard block is 25 banks × 512 words = 12,800 words and the
> baseline image already uses 12,558, so only 968 B are free.  The `-O3`
> prototype below needs ~3.3 KB and **cannot be linked into the shipped ROM**.
> The deliverable candidate replaces the three translation units in place and
> costs **+740 B** while removing **39.22%** of P3 instructions and **4.91%** of
> whole-conversation instructions on the actual `-Os` BIOS basis.
> It has now passed the **official VexRiscv RTL replay**: 1000/1000 records
> bit-exact, Nano tokens identical, P3 mean cycles **77,619.5 → 54,882.5
> (−29.3%)**, and its BIOS fits the hardened ROM with 112 words spare.
> The candidate ROM banks and a rebuilt CPU top (regenerated OpenRAM SRAM +
> 25 banks) also pass: **DRC 0, antenna 0, setup +0.34 ns, hold +0.32 ns**
> at 100 MHz.  See `candidate/README.md` and `candidate/results.json`.

This directory is a **candidate experiment** for the CPU P3 (MoE expert FFN)
operator. It does not modify the frozen baseline
`sources/software/student_mini_scalar.c`, does not replace any delivered P3
record, and is **not** a PROMOTE or target-platform PASS.

Baseline reference (unchanged): 330 CPU P3 records, all PASS, mean
77,619.5 cycles, 184.026 mW.  Those numbers belong to the frozen baseline and
are not reused for the candidate; the candidate needs its own official
VexRiscv replay.

## What is implemented

`student_mini_scalar_p3_opt.c` adds:

1. **Fused gate/up dot products** — one input pass, both projections.
2. **16×16 specialization** — fixed `hidden=16`, `intermediate=16`,
   `rows<=2`, `expert<2`; non-P3 records delegate to the baseline.
3. **Hoisted scale work** — per-row FP32 scale products and precomputed
   Q5.11/Q22 scale significands/shifts; per-output scale validation and bit
   extraction are removed.
4. **INT32 `silu_q11 * up` product** — the product of two INT16 values fits
   INT32; it is widened only for the Q22 requantizer, matching the baseline
   arithmetic exactly.
5. **`route_weight == 0` early exit** — writes canonical +0 without doing the
   expert math; the baseline output is also +0.
6. **Manual 4× unrolling** of the hot dot loops, plus an `-O3
   -finline-functions -funroll-loops` build for the candidate object. Full
   16× unrolling is deliberately avoided because the CPU has a 4 KiB I-cache.

`student_mini_execute_opt()` dispatches P3 to the candidate and P1/P2 to the
frozen baseline. `student_mini_execute_p3_opt()` is the P3-only entry.

## Host bit-exact check

```bash
# WSL/Linux, with a host C compiler on PATH
python3 sources/experiments/p3-opt/run_p3_opt.py
```

The harness compiles:

- baseline: `student_mini_scalar.c` + `operator_scalar.c` with `-O2`;
- candidate: the same baseline objects plus the optimized P3 object with
  `-O3 -finline-functions -funroll-loops`.

It replays all 1000 delivered vectors through both and compares status, count,
output bits, selected ids and primitive witness.

Recorded result (`results.json`):

```json
{
  "status": "PASS",
  "records": 1000,
  "p3_records": 330,
  "baseline_vs_opt_mismatches": 0,
  "p3_baseline_vs_opt_mismatches": 0,
  "p1p2_baseline_vs_opt_mismatches": 0,
  "p3_golden_pass": 320,
  "p3_golden_fail": 0,
  "p3_unsupported_bus_injection": 10
}
```

The 10 `P3-MINI-30` records are the DMA-error/protocol cases. The host scalar
runtime, like the delivered native preflight, returns status 6
(`UNSUPPORTED_BUS_INJECTION`); the CPU adapter resolves that status to the
protocol result. The candidate preserves the baseline status 6 exactly.

## RV32IM instruction-count proxy

```bash
python3 sources/experiments/p3-opt/measure_p3_rv32.py \
  --cc /path/to/riscv-none-elf-gcc \
  --objcopy /path/to/riscv-none-elf-objcopy
```

The script compiles two RV32IM bare-metal harnesses (baseline and candidate),
loads the 330 delivered P3 records, runs both under Unicorn, and compares
dynamic instruction counts and UART checksums.

Recorded result (`rv32_results.json`):

| build | instructions (330 P3 records) | whole image bytes |
|---|---:|---:|
| baseline `-O2` | 11,366,540 | 24,968 |
| candidate code + `-O2 -finline-functions` | 5,350,450 | 28,208 |
| candidate code + `-O3 -finline-functions` | 5,132,493 | 30,496 |
| candidate code + `-O3 -finline-functions -funroll-loops` | 5,027,213 | 30,436 |

The default candidate is the last row: **55.77% fewer instructions, 2.261×
instruction-count speedup**.  The code changes alone already give most of the
gain; the compiler flags add a few percent.  The `-O2` variant keeps the image
about 2.2 KiB smaller, which matters for the 4 KiB CPU I-cache; the official
VexRiscv replay should decide between the two variants.  Both variants pass the
host bit-exact check (`results.json` for the default and `results_o2.json` for
the smaller-code variant).  The whole-image byte counts include the harness and
the baseline P1/P2 code, not only the P3 kernel.  Ablation JSONs:
`rv32_results.json`, `rv32_results_o3_no_unroll.json`, `rv32_results_o2.json`.

Both builds produced the same UART checksum (`2245558578`) and record count
(`330`).

## NanoChat conversation impact

The same expert optimization is also available for the NanoChat runtime as
`mini_native_scalar_expert_opt()` in `student_mini_native_nano_p3_opt.c`.  It
preserves the Nano model's K-major weight layout, which differs from the
baseline P3 operator's weight layout.

Host bit-exact check (`run_nano_conversation_opt.py`):

- weather image: `今天天气怎么样？`, 11 prompt tokens, 11 generated tokens,
  `p1=1 p2=10 p3=42`, baseline and candidate both produce
  `67,69,84,97,90,56,71,51,82,8,4`; complete `mini_native_result` match `1`.
- sqrt image: `根号5=？`, 8 prompt tokens, 11 generated tokens,
  `p1=1 p2=10 p3=36`, same tokens and match `1`.

```bash
# host bit-exact conversation check
python3 sources/experiments/p3-opt/run_nano_conversation_opt.py

# RV32IM conversation instruction-count proxy
python3 sources/experiments/p3-opt/measure_nano_conversation_rv32.py \
  --cc /path/to/riscv-none-elf-gcc \
  --objcopy /path/to/riscv-none-elf-objcopy
```

RV32IM instruction-count proxy for the **complete conversation**:

| question | baseline instructions | candidate instructions | reduction | speedup |
|---|---:|---:|---:|---:|
| 今天天气怎么样？ | 6,379,352 | 5,794,681 | **9.17%** | 1.101× |
| 根号5=？ | 5,559,114 | 5,057,343 | **9.03%** | 1.099× |

The UART checksums match for both questions.  This is the direct answer to
"how much did the conversation latency decrease" at the instruction-count
level: **about 9%**, not 55.8%.  The P3 operator itself is 55.8% cheaper, but
P3 is only about 16% of the whole conversation's instructions; the rest is
P1/P2 attention, RMSNorm, LM head, routing and runtime overhead.

These are still **instruction-count proxies under Unicorn**, not official
VexRiscv RTL cycles or power.  The candidate also increases the whole firmware
image from 27,672 to 30,976 bytes, so the 4 KiB I-cache must be measured in the
official RTL replay before claiming the cycle-level conversation gain.
Conversation result files: `nano_conversation_results.json`,
`nano_sqrt_results.json`, `nano_conversation_rv32_results.json`,
`nano_sqrt_rv32_results.json`.

**This is not VexRiscv RTL cycle or power evidence.** It is an instruction-count
proxy under Unicorn. The official CPU P3 baseline replay binary, ROM/SDRAM
images and full BIOS build are not included in the delivery, so the candidate
must still be replayed in the official environment to claim target cycles,
counters or power. Do not reuse the baseline `P3` 77,619.5-cycle / 184.026 mW
numbers for the candidate.

## Candidate firmware integration

For a candidate-only BIOS build, link:

```text
student_mini_scalar.c
operator_scalar.c
student_mini_scalar_p3_opt.c
```

and call:

```c
#include "student_mini_scalar_p3_opt.h"
...
student_mini_execute_opt(p, &result);
```

`candidate.patch` contains the candidate-only session change (guarded by
`COURSE_CPU_P3_OPT`); apply it with `git apply --ignore-whitespace` because the
delivered source uses CRLF.  The candidate BIOS Makefile must add
`student_mini_scalar_p3_opt.o`, define `COURSE_CPU_P3_OPT`, and compile the
optimized object with `-O3 -finline-functions -funroll-loops`; keep
`-ffp-contract=off -fno-fast-math`.  Build into a new candidate directory; do
not overwrite the baseline BIOS or its evidence.

## Recorded environment

- Host check: x86-64 GCC 15.2.0 (WSL).
- RV32IM proxy: xPack GNU RISC-V Embedded GCC 15.2.0,
  `-march=rv32im -mabi=ilp32`, Unicorn 2.1.4.
- The official VexRiscv replay environment is not in this delivery; the
  candidate still needs that replay for target cycles and power.

## Boundaries

- Frozen numeric contract: no INT4, no reduced accumulation width, no fast-math,
  no approximate SiLU/exp, no changed Q5.11/Q22 rounding.
- The CPU P3 baseline is VexRiscv executing scalar C, not a separate P3
  hardware block. This candidate is a runtime/algorithm-layer candidate.
- Microarchitecture (custom P3 instruction/accelerator) and physical/power
  (clock gating, floorplan) are separate candidate layers and are not touched
  here.
- The dedicated accelerator P3 belongs to the separate CPU + accelerator
  course (route A), not this package.
