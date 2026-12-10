# CPU P3 + Nano software candidate (no CPU-core RTL change)

This candidate keeps the delivered `VexRiscv_Full_4k` core, ISA, caches and
peripherals.  It changes only the firmware/ROM image and re-hardens the 25 ROM
banks; the CPU top is rerouted only because the new bank pin positions differ.

## Changes

- P3 scalar: fused GEMV, 16x16 specialization, Q5.11 shift, Q22 requant;
- Nano expert: full 16x16 fused / 4x-unrolled expert with compact Q22;
- Nano objects built with `-O2`; BIOS with `-ffunction-sections
  -fdata-sections -Wl,--gc-sections`;
- no custom instruction, no new CPU core, no cache-macro change.

| item | value |
|---|---:|
| hardened ROM capacity | 12,800 words |
| baseline BIOS | 12,558 words |
| candidate BIOS | **12,420 words** |
| spare | 380 words |

## Results

| check | result |
|---|---|
| RTL records | **1000/1000**, 12 sessions, **12,000 checks, 0 mismatches** |
| RTL Nano | **12/12** token-exact |
| gate-level records | **1000/1000**, 0 mismatches, 11-token Nano exact |
| gate cycle count | **134,101,817** (equal to the RTL trace) |
| P1 operator | 24,506.2 -> 22,075.2 cycles (1.110x) |
| P2 operator | 40,836.5 -> 36,707.3 cycles (1.113x) |
| P3 operator | 77,619.5 -> 45,167.6 cycles (1.718x) |
| three-operator geometric | **1.2851x (+28.51%)** |
| weather Nano E2E | 12,581,881 -> **9,530,542 cycles (-24.25%)**; 125.819 -> 95.305 ms |
| Nano P1 first token | 4,088,885 -> 3,119,046 cycles (-23.72%) |
| Nano P2 decode mean | 798,872 -> 641,124 cycles/token (-19.75%) |
| Nano P3 full session | 12,077,850 -> 9,530,542 cycles (-21.09%, same-session RTL basis) |

Evidence: `nano12/result.json`, `gate_1000_results.json`.

## Physical

- 25/25 ROM banks: DRC 0, antenna 0, min setup **+2.26 ns**, min hold
  **+3.11 ns**; every routed bank netlist was swept over all 512 words and
  matches the BIOS image (25 banks x 512 = 12,800 words, 0 mismatches);
- routed top after five antenna-repair rounds: DRC **0**, antenna **0**,
  setup **+0.290 ns**, hold **+0.202 ns**, Fmax **102.99 MHz**, area
  **8,937,580 um^2** (+0.25% vs the delivered baseline, within the 5% gate),
  269,636 stdcells; total ROM-bank area 370,787 um^2 (-2.69% vs the delivered
  candidate banks);
- 25 ROM-bank macros + 12 OpenRAM SRAM macros; GDS streamed with KLayout
  `def2stream.py` (see `physical/gds_manifest.json`).

Evidence: `physical/bank_physical_results.json`,
`physical/top_physical_results.json`.

## Power / side effects

The 30 P1/P2/P3 traffic-counter windows are replayed on the routed top
(`nanosw_power.py`) and reported by OpenROAD `report_power`; results are in
`power_activity_results.json`.  Mean routed-gate power and energy:

| operator | candidate mW | baseline mW | delta | candidate energy | baseline energy | delta |
|---|---:|---:|---:|---:|---:|---:|
| P1 | 178.020 | 180.297 | -1.26% | 22.40 uJ | 30.81 uJ | -27.30% |
| P2 | 178.017 | 180.788 | -1.53% | 22.44 uJ | 31.06 uJ | -27.76% |
| P3 | 178.027 | 184.026 | -3.26% | 59.06 uJ | 98.75 uJ | -40.19% |

Minimum SAIF annotation is **98.74%**.  Using the P3 mean power over the
full-session times, the Nano energy estimate is **22.40 mJ -> 16.97 mJ
(-24.25%)**; this is an estimate, not a separate Nano SAIF window.  Traffic
over the 1000 records:

| counter | baseline | candidate | delta |
|---|---:|---:|---:|
| cycles | 47,585,882 | 34,670,602 | -27.14% |
| instructions | 23,006,955 | 19,473,310 | -15.36% |
| I-bus bytes | 15,287,872 | 8,076,832 | -47.17% |
| D-bus bytes | 7,344,766 | 6,793,254 | -7.51% |
| DMA bytes | 480 | 480 | 0 |

The Nano session traffic also falls: 12,077,850 -> 9,530,542 cycles,
7,845,041 -> 6,218,094 instructions, 1,979,712 -> 1,536,896 I-bus bytes,
1,916,236 -> 1,371,424 D-bus bytes, DMA 0.  No constrained metric regresses.

## Reproduce

```bash
# RTL candidate + 12 Nano sessions
python sources/experiments/p3-opt/candidate_nano_sw/build_candidate.py ...

# 25 banks (ORFS)
bash /mnt/d/student-mini-v1-cpu-gpu-build/run_nanosw_banks.sh

# full-SoC mapped gate 1000-record replay
python sources/experiments/p3-opt/candidate_nano_sw/nanosw_boundary_ref_trace_build.py
bash /mnt/d/student-mini-v1-cpu-gpu-build/run_nanosw_boundary_sim.sh
python sources/experiments/p3-opt/candidate_nano_sw/verify_boundary_1000.py

# routed top signoff / power
python sources/experiments/p3-opt/candidate_nano_sw/collect_top_physical.py
python sources/experiments/p3-opt/candidate_nano_sw/nanosw_power.py
```

## Disclosures

- The routed CPU top's pin-level cut exposes the Nano trace UART but does not
  reproduce the per-record `STUDENT_CPU` console UART in gatesim; the
  1000-record gate check is therefore the **full-SoC mapped gate netlist** with
  the 25 candidate ROM banks, whose cycle count and traffic equal the RTL run
  exactly.  The routed top is separately signed off for STA/DRC/antenna/GDS.
- The established Nano baseline 12,581,881 cycles is the gate-level baseline
  basis used by the accepted CPU evidence.  The same-session RTL baseline is
  12,077,850 cycles; both comparisons are reported and both exceed 10%.
- Power SAIF is taken from the routed top activity over the 30 traffic windows;
  the full-SoC mapped gate netlist is the functional 1000-record gate.
- Fallback: the delivered baseline BIOS (12,558 words) still fits the same
  25 x 512 ROM, and the delivered baseline package is unchanged; reverting only
  rebuilds the baseline ROM banks/top, with no ISA or software-ABI change.
- GDS files are kept in the build directory, not committed.
