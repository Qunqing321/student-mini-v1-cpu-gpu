# CPU P3 candidate — size-constrained, ROM-compatible

This directory is the **deliverable candidate** for the CPU P3 optimization.
It is a separate implementation: no file under `sources/software/`,
`sources/integration/`, `data/`, `physical/`, `power/` or `release.json` is
modified.

The earlier `sources/experiments/p3-opt` prototype (55.77% fewer P3
instructions) was built with `-O3 -funroll-loops` and grew the translation
unit by ~3.3 KB.  The frozen CPU ROM hard block is **25 banks × 512 words =
12,800 words**, and the baseline BIOS image already occupies **12,558 words**,
so only **242 words (968 B)** are free.  The prototype cannot be linked into
the shipped ROM.  This candidate is the largest optimization that still fits.

## ROM budget

| item | words | bytes |
|---|---:|---:|
| hardened ROM capacity (25 × 512) | 12,800 | 51,200 |
| baseline BIOS image | 12,558 | 50,232 |
| **headroom** | **242** | **968** |

`check_rom_fit.py` asserts the built `bios.bin` against this budget.

## Design

Instead of linking a second P3 implementation plus a dispatch wrapper, the
candidate **replaces** the three translation units by file name:

| frozen file | candidate file | change |
|---|---|---|
| `software/student_mini_scalar.c` | `vpath/student_mini_scalar.c` | P3 branch replaced; P1/P2 and all status paths unchanged |
| `software/student_mini_native_nano.c` | `vpath/student_mini_native_nano.c` | `mini_native_scalar_expert` replaced |
| `software/operator_scalar.c` | `vpath/operator_scalar.c` | Q5.11 scaling uses an exact shift instead of a 64-bit divide |

The candidate BIOS Makefile (`bios/Makefile`) prepends `vpath/` to `VPATH`
after the frozen LiteX chain, so the same object names resolve to these
sources.  No baseline file changes.

Three exact transformations carry the speedup:

1. **Q5.11 by shift, not division.**  The Q5.11 divisor is always a power of
   two, so round-to-nearest-even is a shift plus a 2-bit correction.  This is
   applied inside the shared library function, so it also speeds up P1/P2 and
   the Nano attention path, and it is **32 B smaller** than the original.
2. **Fused gate/up GEMV** in the P3 kernel: one pass over the 16-element input
   for both projections, 4× unrolled, same addition order.
3. **Constant-scale Q22 requant** in the Nano expert (scale is `2^-6`), which
   removes the last 64-bit divide from the expert.

Everything stays bit-exact: INT8×INT8→INT32 accumulation, INT32
`silu*u`, RNE requantization, no INT4, no reduced width, no approximate
SiLU/exp, no fast-math.

## Code size (RV32IM, `-Os`)

| translation unit | baseline | candidate | delta (GCC 15.2) | delta (GCC 12.2) |
|---|---:|---:|---:|---:|
| `student_mini_scalar.c` → P3 replaced | 3,232 | 3,884 | +652 | +736 |
| `student_mini_native_nano.c` | 6,300 | 6,420 | +120 | +152 |
| `operator_scalar.c` | 9,730 | 9,698 | −32 | −40 |
| **total in ROM** | | | **+740 B** | **+848 B** |

Both compilers fit the 968 B headroom, leaving **228 B** (GCC 15.2) or
**120 B** (GCC 12.2, the more likely LiteX BIOS compiler).  The real
`bios.bin` must still be asserted with `check_rom_fit.py`; if the pinned
compiler overflows, the fallback is to drop the fused GEMV (split = 1), which
removes ~140 B at a small instruction cost.

The `-O3` prototype needed ~3.3 KB and does not fit at all.

### Real BIOS build (LiteX/VexRiscv, `-Os -g3 -fexceptions`)

| image | words |
|---|---:|
| hardened ROM capacity | 12,800 |
| baseline BIOS (this environment) | 12,510 |
| **candidate BIOS** | **12,688** |
| spare | **112** |

The recorded baseline image is 12,558 words; the candidate is +130 words over
it, so it also fits the delivered ROM with 112 words spare.  Object deltas in
the real BIOS build: scalar +700 B, nano +120 B, operator −28 B (**+792 B**).

## Instruction counts (RV32IM, Unicorn; same `-Os` build basis)

| workload | baseline | candidate | reduction | speedup |
|---|---:|---:|---:|---:|
| P3 operator, 330 records | 12,622,017 | 7,671,677 | **39.22%** | 1.645× |
| full NanoChat conversation (weather) | 7,237,400 | 6,881,719 | **4.91%** | 1.052× |

Both UART checksums match the baseline.  These are instruction-count proxies,
not VexRiscv RTL cycles or power.

> Note: the older prototype reported 55.77% / 9.17% against a `-O2` baseline.
> The shipped BIOS is compiled at `-Os`, so those numbers are not a like-for-like
> comparison.  On the actual BIOS basis the size-fitting candidate is
> 39.22% / 4.91%.

## Verification

Host bit-exactness (1000/1000 records, 320 P3 golden, 10 expected
bus-injection cases, 0 mismatches):

```bash
python3 sources/experiments/p3-opt/candidate/verify_host.py \
  --cc /path/to/host-gcc
python3 sources/experiments/p3-opt/candidate/verify_nano.py \
  --cc /path/to/host-gcc
```

RV32IM instruction counts:

```bash
python3 sources/experiments/p3-opt/candidate/measure_candidate_rv32.py \
  --cc /path/to/riscv-none-elf-gcc \
  --objcopy /path/to/riscv-none-elf-objcopy \
  --defs "-DP3_UNROLL=4 -DP3_SPLIT_GATE_UP=0 -DP3_LIB_Q5=0 -DP3_LIB_Q22=1"
python3 sources/experiments/p3-opt/candidate/measure_candidate_nano_rv32.py \
  --cc /path/to/riscv-none-elf-gcc \
  --objcopy /path/to/riscv-none-elf-objcopy
```

## Build integration

`bios/Makefile` selects the candidate sources through `VPATH`, so the frozen
`combined_mini_bios_v2` object list is unchanged:

```make
include $(COURSE_ROOT)/integration/litex/combined_mini_bios_v2/Makefile
VPATH := $(COURSE_CANDIDATE_DIR)vpath:$(VPATH)
student_mini_scalar.o student_mini_native_nano.o: CFLAGS += \
    -DP3_UNROLL=4 -DP3_SPLIT_GATE_UP=0 -DP3_LIB_Q5=0 -DP3_LIB_Q22=1 \
    -DNANO_LIB_Q5=1 -DNANO_LIB_Q22=0
```

`build_candidate.py` patches `Builder.add_software_package("bios", ...)` to
this directory, regenerates the 1000-record input container
(`prepare_rtl_inputs.py`), and builds the BIOS/ROM:

```bash
python3 sources/experiments/p3-opt/candidate/prepare_rtl_inputs.py --output <inputs-dir>
python3 sources/experiments/p3-opt/candidate/build_candidate.py \
  --image-dir <selected-native-image> --baseline-input-dir <inputs-dir> --output <work>
python3 sources/experiments/p3-opt/candidate/check_rom_fit.py <work>/soc/software/bios/bios.bin
```

Required outside this package: LiteX/LiteDRAM/Migen at the pinned release,
Verilator, a RISC-V bare-metal toolchain, and `VexRiscv_Full_4k.v`.

### Environment reproduced in WSL

The exact `VexRiscv_Full_4k.v` (SHA-256 `1ee38dc4…`) is
`VexRiscv_Full.v` from the `pythondata-cpu-vexriscv` **2026.04** tag; the
generator file SHAs in `build/vexriscv-profiles/manifest.json` match that tag.

The LiteX simulator build used here needed these non-root WSL fixes:

- Python 3.12 venv with `litex`, `litedram`, `liteeth`, `litescope`,
  `litepcie`, `pythondata-cpu-vexriscv`, `pythondata-software-picolibc`,
  `pythondata-software-compiler_rt`, `meson`, `ninja`;
- `libevent-dev`, `libjson-c-dev` and `zlib1g-dev` unpacked to `~/simdeps`
  (headers are not installed on the host);
- a small `cc` wrapper that appends the host include paths *after* the user
  flags (the stock wrapper put the host `error.h` first) and downgrades GCC
  15's `incompatible-pointer-types` error for the optional LiteX modules; the
  `c++` wrapper keeps the host include order (required by `<cmath>`);
- a no-op `ccache` shim (the Verilator C++ rule calls `ccache g++` but ccache
  is not installed);
- the SoC has no Ethernet/Video PHY, so `build_sim.sh` is built with
  `MODULES="serial2console clocker spdeeprom jtagremote"`;
- the simulation runs with
  `LD_PRELOAD="/usr/lib/x86_64-linux-gnu/libjson-c.so.5 /usr/lib/x86_64-linux-gnu/libevent_core-2.1.so.7"`
  because LiteX modules resolve those symbols from the main binary.

## Official VexRiscv RTL replay

The candidate BIOS was built with the real LiteX/VexRiscv SoC and replayed on
the exact `VexRiscv_Full_4k` RTL (SHA-256 `1ee38dc4…`).

| check | result |
|---|---|
| delivered CPU records compared | 1000 |
| record mismatches (status/bits/selected/primitive) | **0** |
| Nano conversation tokens | `67,69,84,97,90,56,71,51,82,8,4` = baseline |
| Nano P1/P2/P3 calls | 1 / 10 / 42 = baseline |

Mean cycles on the same RTL (candidate) vs the delivered baseline records:

| operator | baseline | candidate | reduction |
|---|---:|---:|---:|
| P1 | 24,506.2 | 21,269.4 | **13.2%** |
| P2 | 40,836.5 | 34,121.4 | **16.4%** |
| P3 | 77,619.5 | 54,882.5 | **29.3%** |

P1/P2 also improve because the Q5.11 shift change lives in the shared
`operator_scalar.c`; their outputs are unchanged and still bit-exact.

The replay evidence is `rtl_replay.json`; the transcript is
`<work>/console.log` (kept outside the package because of its size).

### Candidate bank hardening (done here)

All 25 candidate ROM banks were re-hardened with OpenROAD 26Q2 + ORFS
2026-05-13 + the bundled sky130hd platform (`NUM_CORES=2`):

| check | result |
|---|---|
| banks with LEF + LIB abstract | **25 / 25** |
| detailed-route DRC 0 | **25 / 25** |
| antenna violating nets/pins 0 | **25 / 25** |
| worst setup slack | **+1.557 ns** |
| worst hold slack | **+3.217 ns** |
| same 300×300 size / 44 pins as delivered | 25 / 25 |
| pin positions identical to delivered | **0 / 25** |

Evidence: `bank_physical_results.json`, `abstract_compare_candidate.json`.

Because the pin positions differ from the delivered abstracts, these banks are
valid macros but are **not drop-in compatible** with the existing routed CPU
top; a new top was therefore built (below).

### Candidate SRAM + top rebuild (done here)

The CPU top uses **12 instances of one OpenRAM macro**, `vortex_sp_32x1024_w4`
(32-bit, 1024 words, 4 write-mask bits, 1 write + 1 read port).  It was
regenerated with OpenRAM 1.2.50 on the sky130 PDK:

| item | value |
|---|---|
| macro size | **698.51 × 665.42 µm** |
| pins / power pins | 94 / `vccd1`, `vssd1` |
| OpenRAM flow | magic + netgen + ngspice + sky130, analytical timing |

The top was rebuilt with OpenROAD 26Q2 + ORFS 2026-05-13, using
`6_final.v` as the gate netlist, the 6 new SRAM views and the 25 candidate
ROM banks, at the delivered 5200×4600 floorplan.

| check | candidate | delivered baseline |
|---|---:|---:|
| setup worst slack | **+0.3397 ns** | +0.0648 ns |
| hold worst slack | **+0.3194 ns** | +0.3252 ns |
| Fmax | **103.5 MHz** | — |
| detailed-route DRC | **0** | 0 |
| antenna violating nets / pins | **0 / 0** | 0 / 0 |
| vectorless power | 969.47 | 959.29 (same units) |
| instance area | 8,938,110 µm² | 8,915,120 µm² |
| stdcells | 269,555 | 270,293 |

The antenna repair needed the fill cells removed first (ORFS writes 1.8 M
fill cells into `5_route.odb`); after that, one default round reached 0/0.

Evidence: `top_physical_results.json`; SRAM views in `physical/sram/`.
The vectorless power is **not** the 30-seed gate-level activity power.

## Candidate 30-seed gate-level activity power

The candidate now has its own 30-record gate-level activity power run on the
**rebuilt routed top** (no baseline power number is reused):

1. the candidate boundary netlist runs the complete candidate firmware with the
   executed reference SDRAM model and the generated `.init` images; the
   transcript is normal (`STUDENT_CPU_DMA_PROBE status=0`, all measured records
   `status=0`) and the CPU traffic-counter markers define the windows;
2. the recorded DFI/serial input trace is replayed on the routed candidate top
   plus the 25 routed candidate ROM banks and the regenerated OpenRAM SRAM
   interface, using the cycle-accurate
   `physical/sram/vortex_sp_32x1024_w4_cycle.v` gatesim view (the OpenRAM
   behavioural view stalls Verilator 5.050); each traffic-counter window becomes
   a SAIF of the **routed netlist's own switching**;
3. OpenROAD 26Q2 `report_power` runs on the routed `6_final.odb` with its SDC
   and extracted SPEF at `sky130hd tt, 25 C, 1.8 V`, for the top and each of the
   25 banks; the per-record total is top + 25 banks.

| operator | candidate mean | baseline reference | delta | candidate mean energy | baseline energy | energy delta |
|---|---:|---:|---:|---:|---:|---:|
| P1 (10 seeds) | **178.798 mW** | 180.297 mW | **−0.83%** | **22.58 µJ** | 30.81 µJ | **−26.72%** |
| P2 (10 seeds) | **178.798 mW** | 180.788 mW | **−1.10%** | **22.54 µJ** | 31.06 µJ | **−27.46%** |
| P3 (10 seeds) | **178.804 mW** | 184.026 mW | **−2.84%** | **70.39 µJ** | 98.75 µJ | **−28.72%** |

The average power is close to flat across the three operators because clock and
sequential power dominate; the candidate's main power benefit is the shorter
measured window (energy).  The top contributes about 170.49 mW and the 25 ROM
banks about 8.31 mW.  The ROM banks are idle during the measurement windows
(their address/data pins are constant; the firmware runs from on-chip SRAM), so
their power is clock tree + leakage + pin switching; this is why the candidate
bank total is below the delivered baseline's bank total.

The SAIF pins are 98.76% annotated (the remaining pins are antenna diodes).  The
regenerated OpenRAM internal power is not used (the analytical model is not
characterised); pin switching and leakage are retained, as in the delivered
baseline flow.

**Disclosure:** the ASIC netlist has no FPGA-style register initial values, so
its power-up UART/DFI pin state is not bit-identical to the RTL reference.  The
power run therefore measures the routed netlist's own activity over the
candidate traffic-counter windows and does **not** claim a routed-netlist
port-by-port output comparison; the official candidate VexRiscv RTL replay
(`rtl_replay.json`, 0/1000 record mismatches, matching Nano tokens) remains the
functional gate.  The candidate boundary trace was built with Verilator 5.050
(the frozen flow pins 5.040); the boundary netlist itself is traced with the
executed reference SDRAM model.

Evidence: `power_activity_results.json` (30 records, per-record begin/end,
toggles, top/bank split, annotation, energy).

## A1 backend response time (routed gatesim)

The baseline A1 run is complete. The official 12,558-word baseline ROM was
recovered from the 25 delivered routed ROM banks (12,800 words dumped with the
sky130 functional cell models). A live 4-bank SDRAM model, initialized from the
existing `sim_mem_1..4.init` images, lets the delivered routed baseline top
execute the full firmware; the model reproduces the official boundary trace's
`dfi_p0_rddata`/`rddata_valid` with **0 mismatches over 103,431,206 cycles**.

The delivered routed baseline top then runs to
`STUDENT_CPU_COMPLETE count=1000` (`DMA_PROBE status=0`; the 30 expected
fault-injection records at 290–299, 620–629 and 950–959 carry `status=5`, the
other 970 carry `status=0`) and to the Nano completion
(`prompt_tokens=11`, `status=0`, count=11, tokens
`67,69,84,97,90,56,71,51,82,8,4`).

| A1 item | baseline | candidate |
|---|---:|---:|
| Nano begin cycle | 92,906,894 | 110,935,502 |
| Nano begin host | 46,603.242476 s | 28,730.406925 s |
| Nano end cycle | 110,712,740 | 133,764,404 |
| Nano end host | 55,042.498175 s | 35,207.406811 s |
| **A1 host time** | **8,439.255699 s** | **6,477.000 s** |
| **A1 cycles** | **17,805,846** | **22,828,902** |
| Nano compute cycles | 12,581,881 | 13,005,848 |
| Nano status / tokens | 0 / match | 0 / match |

Hardware-time latency from the firmware mcycle counters (100 MHz; not the A1
gatesim host time):

| latency item | baseline live | candidate | reference |
|---|---:|---:|---:|
| TTFT | 43.012 ms | 40.774 ms | 40.889 ms |
| TPOT (mean ITL) | 8.280 ms | 8.928 ms | 7.989 ms |
| E2E compute | 125.819 ms | 130.058 ms | 120.779 ms |
| ITL range | 7.485–9.103 ms | 7.835–10.054 ms | 7.207–8.798 ms |

The candidate's TTFT is faster, but its decode ITL/TPOT and compute E2E are
slower. The A1 host-time advantage is a gatesim host artifact; the hardware-time
E2E is 3.37% higher than the baseline live. The report's CPU C1 120.39 →
107.28 ms is a different candidate and not this result.

RTL operator profiling (official VexRiscv RTL replay; 1000/1000; 0 mismatches):

| operator | baseline mean cycles | candidate mean cycles | speedup |
|---|---:|---:|---:|
| P1 | 24,506.2 | 21,269.4 | 1.152× |
| P2 | 40,836.5 | 34,121.4 | 1.197× |
| P3 | 77,619.5 | 54,882.5 | 1.414× |
| total | 47.586M | 36.731M | 1.296× |

The operator kernels are faster, but the Nano E2E is slower; the report's 44%
function-level software-division profiling remains `rv32_prof.py` approximate
and is not replaced for the C1.

GDS was generated for the current candidate with KLayout 0.30.0 and ORFS
`def2stream.py`: 25 bank streams and a top stream. `def2stream` reported matching
GDS for every LEF cell and no orphan cells; the top bbox is 5200 × 4600 µm
(matching the DEF die) and contains 25 bank macros and 12 SRAM macros. The top
stream is 243,621,362 bytes, SHA-256
`dcfcc45c62fc9750c59caf1d62c28d30e628dbc566a2c0fde4b30cce19abb6d4`; the
artifacts live in `/mnt/d/student-mini-v1-cpu-gpu-build/gds-candidate/` and are
not committed. No new DRC/LVS was run on the stream; the routed-stage DRC/antenna
results remain 0. The report's C1 `cpu-p3-cfu-w8a8` remains a separate candidate
with its own no-GDS limitation. An 8-token `根号5=？` A1 was attempted: the
LiteX/Vsim session passes with `prompt_tokens=8` and tokens
`67,69,84,97,90,56,71,51,82,8,4`, but the routed gate-level netlist completed
200M cycles without `NANO_BEGIN`; no 8-token A1 host time is claimed. The
measured A1 remains the 11-token weather session.

The candidate's A1 host time is **23.25% lower**, but its Nano window is
**28.21% more cycles** than the baseline. The host-time difference is dominated
by the simulator's per-cycle cost: the candidate run used boundary-trace replay
(no live SDRAM model), while the baseline run used the delivered routed top
with the validated live SDRAM model. **A1 host time is gatesim wall-clock time,
not silicon or RTL latency**; the cycle counts are also reported. The
candidate's measured delivery advantage remains power/energy (−26.7% to
−28.7%), not cycle latency.

The A1 session is the **11-token NanoChat conversation** (question
`今天天气怎么样？`) used by the accepted candidate A1. The 8-token `根号5=？`
session was exercised in the Vsim reference, but the routed gate-level netlist
did not reach the Nano session with the same image; the 8-token A1 remains a
disclosed gap.

Evidence: `qa_response_results.json`; baseline timestamps in
`/mnt/d/student-mini-v1-cpu-gpu-build/baseline-gatesim/baseline-timing-live-sdram-ext/`;
live-model validation in `sdram_model_test2.log` (0 mismatches / 103,431,206
cycles).

## 12 frozen Nano sessions (candidate RTL)

All 12 frozen Nano questions from `data/nano/sessions.json` were replayed on
the candidate VexRiscv RTL with the same candidate ROM; only the external SDRAM
image changed.  Every run also completed the full 1000-record baseline
(`STUDENT_CPU_COMPLETE count=1000`).  Tokens match the frozen golden
**12/12**, and all 12 Nano sessions complete.  The 12 consoles were
independently re-parsed against `data/records/cpu.jsonl`: **12,000 record
checks, 0 status/bit/selection mismatches**, and **12/12 token-exact Nano
sessions** (`nano12/verification.json`).

| # | question | generated tokens | result |
|---:|---|---|---|
| 0 | 你好呀 | 23,52,109,4 | PASS |
| 1 | 早上好 | 23,52,109,4 | PASS |
| 2 | 嗨 | 23,52,109,4 | PASS |
| 3 | 你叫什么 | 67,73,58,30,68,8,4 | PASS |
| 4 | 你是谁呀 | 67,73,58,30,68,8,4 | PASS |
| 5 | 介绍自己 | 67,73,58,30,68,8,4 | PASS |
| 6 | 今天天气怎么样？ | 67,69,84,97,90,56,71,51,82,8,4 | PASS |
| 7 | 今天会下雨吗？ | 67,69,84,97,90,56,71,51,82,8,4 | PASS |
| 8 | 现在冷不冷？ | 67,69,84,97,90,56,71,51,82,8,4 | PASS |
| 9 | 一加一等于几？ | 92,16,15,8,4 | PASS |
| 10 | 1+1是多少？ | 92,16,15,8,4 | PASS |
| 11 | 一加一？ | 92,16,15,8,4 | PASS |

Evidence: `nano12/result.json` and the 12 `nano12/qNN-console.log`
transcripts (each with `STUDENT_CPU_COMPLETE count=1000` and the matching
Nano tokens).  The candidate replay ran on the VexRiscv RTL, not the routed
gate netlist; gate-level 12-session evidence is still separate.

## Remaining for full delivery

The candidate banks, rebuilt top, 25 bank GDS streams + top GDS, 30-seed power
run, A1 response-time run and 12 frozen Nano sessions are complete.  The
remaining correctness step is a routed-gate replay of the full 1000-record
baseline; the remaining release step is to wire this independent candidate
entry into the top-level `release.json` / `data/candidates.json` without
changing any baseline field.

Evidence: `bank_diff.json` (25/25 banks change), `bank_synth.json`,
`bank_physical_results.json`, `abstract_compare_baseline.json`,
`top_physical_results.json`, `physical/gds_manifest.json`, and
`power_activity_results.json`.

The local EDA stack used: OpenROAD 26Q2 + ORFS 2026-05-13 + sky130hd,
OpenRAM 1.2.50 with magic/netgen/ngspice.  The delivered `orfs-clean-aabf2a`
version was not available, so this is a new implementation, not a bit-exact
reproduction of the delivered physical views.
