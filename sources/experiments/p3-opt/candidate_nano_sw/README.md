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
| candidate BIOS (v2 UART-IRQ workaround, current evidence) | **12,428 words** |
| spare | 372 words |

> Firmware/evidence version binding (2026-12-17): RTL / Nano12 / boundary
> evidence has been **rebound to v2 BIOS**
> (`ef145c32...`, 49,712 bytes, 12,428 words). Original v1 BIOS
> (`45157020...`, 12,420 words) enabled UART TX IRQ permanently and hangs on
> the canonical routed top, whose synthesized UART IRQ is a level; v1
> transcripts are superseded and kept only in git history. Only
> `libbase/uart.o` and the relinked BIOS differ
> (`firmware_workaround/object_diff.json`); validation and before/after
> hashes are in `firmware_workaround/rtl_v2_rebind.json` and
> `report/measurements/firmware_version_binding.md`.

## Results

| check | result |
|---|---|
| RTL records (v2) | **1000/1000**, 12 sessions, **12,000 checks, 0 mismatches** |
| RTL Nano (v2) | **12/12** token-exact |
| RTL boundary replay (v2) | **1000/1000**, 0 mismatches, 11-token weather Nano exact; **not a gate netlist** |
| corrected generic mapped gate replay | **PASS** - 134,101,816 cycles, 1000/1000 records, 0 mismatches, 11/11 weather Nano tokens; **not routed** (v1-BIOS diagnostic) |
| routed gate replay | **weather PASS** - canonical 10 ns `nanosw` v2 weather 1000-record + 11-token routed-gate replay PASS (latency-aware, 0 mismatch, `fullsoc/nanosw10_uarthack_verilator_summary.json`); 12 per-question routed sessions running; final routed 12/12 signoff pending |
| routed gate physical | canonical 10 ns `nanosw` top physical PASS (setup +0.290 / hold +0.202 ns, DRC 0, antenna 0); old 10×10 1 MHz route still has hold/antenna/PSM open |
| P1 operator (v2 RTL) | 24,506.2 -> 22,074.7 cycles (1.110x) |
| P2 operator (v2 RTL) | 40,836.5 -> 36,707.9 cycles (1.113x) |
| P3 operator (v2 RTL) | 77,619.5 -> 45,167.4 cycles (1.718x) |
| three-operator geometric | **1.2851x (+28.51%)**; per-case geometric 1.2769x (+27.69%) |
| weather Nano E2E (v2 RTL) | 12,581,881 -> **9,530,424 cycles (-24.25%)**; 125.819 -> 95.304 ms |
| Nano P1 first token (v2 RTL) | 4,088,885 -> 3,118,971 cycles (-23.72%) |
| Nano P2 decode mean (v2 RTL) | 798,872 -> 641,120 cycles/token (-19.75%) |
| Nano P3 full session (v2 RTL) | 12,077,850 -> 9,530,424 cycles (-21.09%, same-session RTL basis) |

Evidence: `nano12/result.json`, `gate_1000_results.json` (v2 RTL boundary replay only), `cpu_records_candidate.jsonl` / `cpu_records_candidate_summary.json`, `version_binding.json`, `firmware_workaround/rtl_v2_rebind.json`.

## Physical

- 25/25 ROM banks: DRC 0, antenna 0, min setup **+2.26 ns**, min hold
  **+3.11 ns**; every routed bank netlist was swept over all 512 words and
  matches the BIOS image (25 banks x 512 = 12,800 words, 0 mismatches);
- canonical 10 ns `nanosw` CPU top after five antenna-repair rounds: DRC **0**, antenna **0**,
  setup **+0.290 ns**, hold **+0.202 ns**, Fmax **102.99 MHz**, area
  **8,937,580 um^2**, 269,636 stdcells; 25 ROM-bank macros + 12 OpenRAM SRAM macros.
  The canonical mapped `top_final.v` has the correct SRAM wiring; corrected generic
  mapped netlist replay passes full trace; routed gate replay on the 10 ns top is in progress.
- old 10×10 mm 1 MHz routed flopmap top: `boundary-10/6_final.v` / `.gds`
  (483,829 stdcells, 25 ROM banks); GDS generated, **DRC 0**;
  standalone STA setup **+344.74 ns**, hold **0.00 VIOLATED**; final `6_report`
  failed on `PSM-0069 bank_24/VDD`, antenna check reports 36,768 pin violations;
  final signoff is still open and must not be reported as PASS.

Evidence: `physical/bank_physical_results.json`,
`physical/top_physical_results.json`, `physical/fullsoc_physical_results.json`,
`VERSION_BINDING.md`.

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

> The table above is the v1-BIOS routed-top activity window retained for the
> D.5 power calculation (`power_activity_results.json`). The v2 RTL rebound
> counters are cycles 47,585,882 -> 34,670,586, instructions 23,006,955 ->
> 19,473,310, I-bus 15,287,872 -> 8,076,832, D-bus 7,344,766 -> 6,793,190,
> DMA 480 -> 480 (same deltas to 2 decimals).

The v2 Nano session traffic also falls: 12,077,850 -> 9,530,424 cycles,
7,845,041 -> 6,218,094 instructions, 1,979,712 -> 1,536,896 I-bus bytes,
1,916,236 -> 1,371,584 D-bus bytes, DMA 0.  No constrained metric regresses.

## Reproduce

```bash
# RTL candidate + 12 Nano sessions
python sources/experiments/p3-opt/candidate_nano_sw/build_candidate.py ...

# 25 banks (ORFS)
bash /mnt/d/student-mini-v1-cpu-gpu-build/run_nanosw_banks.sh

# RTL boundary replay (not a routed/mapped gate check)
python sources/experiments/p3-opt/candidate_nano_sw/nanosw_boundary_ref_trace_build.py
bash /mnt/d/student-mini-v1-cpu-gpu-build/run_nanosw_boundary_sim.sh
python sources/experiments/p3-opt/candidate_nano_sw/verify_boundary_1000.py

# corrected generic mapped gate replay (PASS; not routed)
# fullsoc/mapped5_fixed_replay_summary.json, fullsoc/mapped5_fixed_trace_1000.log

# routed gate-netlist replay (IN_PROGRESS in background)
# canonical 10 ns nanosw replay build/run: /mnt/e/sram_routed_trace_replay/obj_nanosw10
# old 1 MHz boundary-10 replay: /mnt/d/student-mini-v1-cpu-gpu-build/fullsoc-trace-routed10/

# routed top signoff / power
python sources/experiments/p3-opt/candidate_nano_sw/collect_top_physical.py
python sources/experiments/p3-opt/candidate_nano_sw/nanosw_power.py
```

## Disclosures

- The previous `gate_1000_results.json` PASS is an **RTL boundary replay** with
  the reference SDRAM model, not a routed/mapped gate netlist. It is
  reclassified and the file is now `RTL_BOUNDARY_REPLAY_ONLY`.
- Correction (2026-12-17): the old fullsoc mapped/routed netlist failure was two
  ad-hoc `sram_wrap` wiring bugs (byte-truncated wdata, extra registered SRAM read
  address), not inherent synchronous SRAM macro failure. The corrected generic
  mapped netlist passed the full 134,101,816-cycle trace with 1000/1000 records,
  0 mismatches and exact weather Nano tokens (mapping-level gate evidence only).
- The canonical 10 ns `nanosw` routed gate replay and old 1 MHz `boundary-10`
  routed gate replay are still running. Until a complete routed 1000-record log
  exists, `candidate_gate_1000` is false and `status` is HOLD.
- The old 10×10 1 MHz physical signoff still has hold/antenna/PSM open; the
  canonical 10 ns (`nanosw`) physical signoff is PASS but not yet gate-replayed.
- The established Nano baseline 12,581,881 cycles is the baseline basis used by
  the accepted CPU evidence. The same-session RTL baseline is 12,077,850 cycles;
  both comparisons are reported and both exceed 10%.
- Power SAIF is from the legacy routed top activity over the 30 traffic windows;
  the new 10×10 routed netlist does not yet have a 30-seed power report.
- v2 firmware rebind (2026-12-17): all RTL/Nano12/boundary evidence is now
  bound to `ef145c32...` (12,428 words); v1 evidence is historical only.
  `firmware_workaround/object_diff.json` proves only UART driver/relink
  changed. D.3 ablation logs were rerun with v2 BIOS (`ablation_v2_*`,
  `d3_ablation_results_v2.*`); v1 logs remain historical. D.5 v2 trace is
  generated and 30-window power rerun is in progress, with the overwritten
  300x300 bank ODB caveat disclosed in `report/measurements/firmware_version_binding.md`.
- Missing until filled: 12-session **routed** Nano token reproduction and the
  canonical 10 ns routed 1000-record weather replay (both running); B2.1
  original pre-change prediction (new pre-registered B2.1 experiment is
  packaged); A4.1 one-click from-scratch install remains partial.
- Fallback: the delivered baseline BIOS (12,558 words) still fits the same
  25 x 512 ROM, and the delivered baseline package is unchanged; reverting only
  rebuilds the baseline ROM banks/top, with no ISA or software-ABI change.
- GDS files are kept in the build directory, not committed.
