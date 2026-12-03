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
top; a top re-run is still required.

## Remaining for full physical delivery

The candidate still needs its own power and physical rebinding.  The relinked
BIOS shifts almost every word: **all 25 ROM banks change** (about 500 of 512
words each).  Yosys synthesis of the regenerated banks confirms that **every
bank netlist differs structurally** (cell-count deltas up to ~1,000), so the
hardened macros and the routed CPU top must be re-implemented, not reused.

1. ~~re-harden the 25 ROM-bank macros~~ — **done here** (25/25 DRC/antenna
   clean, setup ≥ +1.56 ns);
2. re-run the CPU top P&R, then STA/DRC/antenna — **blocked**: the OpenRAM
   `vortex_sp_32x1024_w4` LEF/LIB/GDS/Verilog and the pre-route mapped netlist
   are not in this package;
3. gate-level power on the routed top with candidate activity — **blocked** by
   the same missing OpenRAM model and the activity-trace inputs;
4. a separate candidate entry in `release.json` / `data/candidates.json`; the
   baseline release stays unchanged.

Evidence: `bank_diff.json` (25/25 banks change), `bank_synth.json`
(25/25 bank netlists structurally different), and `abstract_compare_baseline.json`
(a re-hardened bank has the same 300×300 size and 44 pins but **different pin
positions and timing**, so the delivered top cannot accept it).

This needs a pinned EDA stack that is **not** in this package: OpenROAD + ORFS
+ sky130hd PDK, the OpenRAM SRAM model/lib, and the activity-trace replay
inputs.  A local attempt was made with OpenROAD 26Q2 + ORFS 2026-05-13 + the
bundled sky130hd platform; it runs the bank flow but does not reproduce the
delivered abstracts, which is expected because the original `orfs-clean-aabf2a`
version is not available.  The fresh top run additionally needs the OpenRAM
`vortex_sp_32x1024_w4` LEF/LIB/GDS/Verilog and the pre-route mapped netlist,
neither of which is shipped here.
