# Full-SoC physical prototype (candidate_nano_sw)

This directory holds the reproducible configuration for the routed full-SoC
top used to test whether the candidate firmware could emit the 1000-record UART
log from a routed netlist.

## Result

The physical implementation is complete and clean:

- 12 SRAM macros + 25 ROM banks
- route DRC 0, antenna 0 after 9 rounds
- final report at 12 ns: setup +0.071 ns, hold +0.346 ns, TNS 0
- GDS 443,907,878 bytes, all 25 bank GDS cells matched

The routed **gate functional replay fails**: the netlist never emits UART.
The storage adapter is provisional and its synchronous macro read latency does
not match the asynchronous RTL cache/register-file reads. See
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
