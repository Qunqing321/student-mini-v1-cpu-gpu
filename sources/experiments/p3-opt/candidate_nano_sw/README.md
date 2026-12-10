# CPU P3 + Nano software candidate (no hardware change)

This is the score-first CPU candidate: it keeps the delivered
`VexRiscv_Full_4k` core and the existing CPU physical structure, and changes
only the firmware/ROM content.

## Changes

- P3 scalar: fused GEMV, 16x16 specialization, Q5.11 shift, Q22 requant;
- Nano expert: full 16x16 fused/4x-unrolled expert with compact Q22;
- Nano object built with `-O2`; BIOS built with `-ffunction-sections
  -fdata-sections -Wl,--gc-sections`;
- no custom instruction, no new CPU core, no cache-macro change.

| item | value |
|---|---:|
| hardened ROM capacity | 12,800 words |
| candidate BIOS | **12,420 words** |
| spare | 380 words |

## RTL results

- **1000/1000** delivered records bit-exact; 12 sessions each executed all
  1000 records -> **12,000 checks, 0 mismatches**;
- **12/12** frozen Nano questions token-exact;
- P3 mean cycles 77,619.5 -> **45,167.6** (1.719x); P1 1.110x; P2 1.113x;
  three-operator geometric **1.2851x (+28.51%)**;
- weather Nano cycles 12,581,881 -> **9,530,542** (-24.25%;
  125.819 ms -> 95.305 ms at 100 MHz); **Nano 2-point band**.

Evidence: `nano12/result.json`, `nano12/verification.json`, and the 12
`nano12/qNN-console.log` transcripts.

## Physical

Only the 25 ROM-bank contents change; the CPU core and top-level netlist are
the same as the delivered candidate.  The 25 `banks-nanosw` hard blocks are
being re-hardened; then the top-level STA/DRC/power and a 1000-record gate
replay can reuse the existing routed CPU top with the new bank abstracts.
The previous old gate run (different BIOS) is not reused.

Status: `CANDIDATE_READY_RTL`; physical/promotion gates remain open until the
new banks and top re-signoff pass.
