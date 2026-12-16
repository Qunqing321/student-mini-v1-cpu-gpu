# A2 baseline routed per-case evidence（2026-12-17）

The preserved baseline routed-gate replay
`/mnt/d/student-mini-v1-cpu-gpu-build/baseline-gatesim/baseline-timing-live-sdram-ext/run.log`
(SHA-256 `c577d669fe483a3fcc25f08420eecca8a29d2494174fdbf95527b5d8891efd93`)
is the delivered baseline physical top + 25 delivered routed ROM banks with the
validated live SDRAM model:

- top netlist: `physical/cpu/top/6_final.v.gz` decompressed SHA-256
  `61fae7826ea8a187a77044acdb06fa795c14851279d8ad6025fdc05ecaeeb32a`
  (identical to `build/top_final.v` and `baseline-gatesim/top.v`);
- banks: `physical/cpu/rom-bank-00..24/6_final.v.gz` decompressed
  (e.g. bank 00 SHA-256 `ee4fbbdf...`, identical to
  `baseline-gatesim/banks/student_mini_cpu_rom_bank_00.v`);
- provenance and hashes also recorded in
  `sources/experiments/p3-opt/candidate/qa_response_results.json` (`baseline`
  section), including `gate_program`/`bankset_sha256` and the live SDRAM model
  validation (`cycles=103431206 mismatches=0`).

Independent extraction of the preserved log (`extract_baseline_routed.py`):

| item | result |
|---|---:|
| `STUDENT_CPU` records | **1000 / 1000** |
| payload mismatches vs golden `data/records/cpu.jsonl` | **0** |
| `STUDENT_CPU_COMPLETE count=1000` | true |
| weather Nano token lines | **11/11 exact** (`67,69,84,97,90,56,71,51,82,8,4`) |
| `STUDENT_NATIVE_CPU_COMPLETE` | present |

Packaged evidence:

- `cpu_records_baseline_routed.jsonl` — 1000 baseline-routed per-case rows
  (ordinal, case, seed, input SHA, routed-gate observation, payload match);
- `cpu_records_baseline_routed_summary.json` — extraction summary;
- `fullsoc/baseline_routed_gate_run.log` — preserved original replay log copy.

This fills the **pre-optimization routed** place of A2 for the 1000 records
(100 cases x 10 seeds across P1/P2/P3) with routed gate execution. The
post-optimization routed place is supplied separately by the canonical 10 ns
`nanosw` routed top independent-memory replay once complete; candidate RTL
place is `cpu_records_candidate.jsonl` and baseline RTL place is
`data/records/cpu.jsonl`.
