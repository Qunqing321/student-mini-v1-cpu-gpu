# Full-SoC physical prototype (candidate_nano_sw)

> **最终状态（2026-12-18 v2final）**：当前交付为 `PROMOTE`；v2final routed-gate weather 1000/1000 records（0 payload mismatch、11/11 tokens）与 q00..q11 12/12 sessions（12,000 records、0 mismatch、tokens exact）均 PASS，见 `nanosw10_uarthack_verilator_summary.json`、`nanosw10_uarthack_nano12_routed_summary.json`、`nano12_routed_v2final/`。下面关于旧 fullsoc、旧 1 MHz boundary-10 的 “fails / in progress / not yet PASS” 均为历史过程记录，不再代表当前状态。

This directory holds the reproducible configuration for the routed full-SoC
top used to test whether the candidate firmware could emit the 1000-record UART
log from a routed netlist. 历史记录如下。

## Result

The physical implementation is complete and clean:

- 12 SRAM macros + 25 ROM banks
- route DRC 0, antenna 0 after 9 rounds
- final report at 12 ns: setup +0.071 ns, hold +0.346 ns, TNS 0
- GDS 443,907,878 bytes, all 25 bank GDS cells matched

The old fullsoc routed **gate functional replay fails**: the netlist never
emits UART. **Correction (2026-12-17):** the failure came from two ad-hoc
`sram_wrap` wiring bugs (byte-truncated `wdata` and extra registered SRAM read
address), not from synchronous macro read latency. After fixing those two bugs,
the corrected generic mapped netlist completed the full 134,101,816-cycle trace
with 1000/1000 records, 0 mismatches and exact weather Nano tokens; see
`mapped5_fixed_replay_summary.json` and
`../report/measurements/mapped5_fixed_gate_replay.md`. That is mapping-level
gate evidence, not a routed signoff. The canonical 10 ns `nanosw` routed top
physical signoff is PASS and its routed gate replay is in progress. See
`../physical/fullsoc_physical_results.json` and `../CORRECTION.md`.

## Rebuild outline

1. `config.mk` points at the merged netlist and the 12 ns SDC. The route DB is
   `results/sky130hd/cpu_student_mini_physical_top_asic/fullsoc/5_2_route.odb`.
2. `run_fullsoc_gds.sh` merges `6_final.def` with the 25 bank GDS files.
3. `run_fullsoc_verilator_build_progress.sh` builds the routed netlist +
   reference SoC + UART monitor in Verilator; `run_fullsoc_verilator.sh` runs
   it. The run currently produces no UART bytes, which is the failure recorded
   above.

## 2026-12-15 update

The old 12 ns full-SoC SRAM-macro result above remains **not gate-functional**.
A new 10x10 mm flopmap full-SoC route (`boundary-10/6_final.v`, 1 MHz) is the
current functional routed path; its gate replay is in progress in
`/mnt/d/student-mini-v1-cpu-gpu-build/fullsoc-trace-routed10/`. Completion will
write `fullsoc/routed10_trace_1000.log` and `routed10_replay_summary.json`.
New route signoff is still open (hold 0.00 VIOLATED, antenna 36,768 pin
violations, PSM-0069 bank_24/VDD, no 6_final.sdc). See
`report/measurements/routed10_physical_status.md` and
`report/STATUS_ADDENDUM.md`.

`fullsoc/fullsoc_trace_1000.log` in this directory is the **RTL boundary**
trace console (1000 records), not a routed gate log.

## 2026-12-17 update

The ad-hoc `sram_wrap` bugs are fixed in
`/mnt/e/sram_routed_trace_replay/mapped5_fixed.v`; the full generic mapped gate
replay passed 134,101,816 cycles with 1000/1000 records, 0 mismatches and
11/11 weather Nano tokens exact (`mapped5_fixed_replay_summary.json`,
`mapped5_fixed_trace_1000.log`). The canonical 10 ns `nanosw` routed top
(`6_final.v` SHA `e7853cb0...`, physical PASS) is the 100 MHz signoff object;
its routed gate replay build is running separately and is not yet PASS.
