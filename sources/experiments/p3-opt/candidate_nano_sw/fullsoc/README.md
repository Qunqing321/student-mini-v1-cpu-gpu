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
