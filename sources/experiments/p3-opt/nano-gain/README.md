# Nano gain experiments (negative result)

The CPU P3 candidate's Nano E2E is **slower** than the baseline live run:
baseline 125.819 ms (12,581,881 Nano cycles) vs candidate 130.058 ms
(13,005,848 cycles), i.e. +3.37%.  The 12 frozen sessions are token-exact
(`candidate/nano12/result.json`), but Nano gain is 0/2 under the rubric.

## What was tried

All variants used the same image, inputs and RTL replay.  Only the BIOS source
selection and compiler flags changed.

| variant | Nano cycles | vs baseline | note |
|---|---:|---:|---|
| baseline package | 12,581,881 | 0.00% | frozen baseline |
| current candidate | 13,005,848 | +3.37% | Q5/Q22 + P3 scalar |
| compact Nano unroll + P3 split | 12,976,863 | +3.14% | best software attempt |
| full Nano prototype + P3 split/unroll2 | not run | ? | BIOS 12,810 words > 12,800 hardened ROM |
| candidate scalar/operator + baseline Nano | 13,368,849 | +6.25% | baseline Nano slower in this layout |
| baseline scalar + candidate Nano + candidate operator | 13,096,961 | +4.09% | |
| baseline scalar/operator + candidate Nano | 13,391,902 | +6.44% | |
| baseline scalar/Nano + candidate operator | 13,090,748 | +4.05% | |

The compact unroll variant (12,976,863 cycles) still does not beat the
baseline; the full prototype does not fit the 25 x 512-word hardened ROM.

## Conclusion

The Nano E2E is dominated by non-P3/float software operations and code
placement, not by the P3 expert alone.  Micro-optimising the expert cannot
reach the rubric's >=2% Nano gain band.  The report's C1 achieved -11.1% with a
VexRiscv custom-0 Q511/RQ8 CFU (microarchitecture + link-time binding), which
requires a new VexRiscv core, ROM banks, top and physical signoff.  The C1
source/workspace is not present in this repository.

Recommendation for score: keep the current candidate's 12/12 Nano correctness
and power evidence, accept Nano gain 0/2 unless the CFU route is explicitly
funded, and spend the remaining effort on the gate-level 1000-record replay and
PROMOTE/package integration.

**Update:** the CFU route was funded and implemented in
`sources/experiments/p3-opt/candidate_cfu/`.  The CFU candidate reaches
8,738,839 vs 12,581,881 cycles on the weather session (-30.54%) with 12/12
token-exact Nano sessions and 1000/1000 bit-exact records, i.e. the Nano
2-point band.  See `candidate_cfu/README.md`; its physical re-signoff is still
pending.

**Better path found:** the same Nano gain does **not** require the CFU core.
`sources/experiments/p3-opt/candidate_nano_sw/` keeps the delivered VexRiscv
core and changes only firmware/ROM (full 16x16 Nano expert, `-O2`,
`--gc-sections`).  It reaches **9,530,542 vs 12,581,881 cycles (-24.25%)**,
12/12 token-exact Nano, 12,000 record checks with 0 mismatch, and P3 operator
gain +28.51%.  This candidate avoids the cache-macro CFU physical blocker.
The 25 ROM banks were re-hardened (new pin positions) and the CPU top was
rerouted to those abstracts; the final top is DRC 0 / antenna 0 with setup
+0.290 ns and hold +0.202 ns.  A full-SoC mapped gate netlist with the same 25
ROM banks replays all 1000 records and the 11-token weather Nano with 0
mismatches.  See `candidate_nano_sw/README.md`, `physical/*.json` and
`gate_1000_results.json`.
