# Correction: routed-gate CPU evidence

The earlier `gate_1000` claim was not a gate-netlist result. `gate_1000_results.json`
and `nanosw-boundary-ref-trace/console.log` are produced by the **RTL boundary
replay** with the reference SoC SDRAM model. No mapped or routed gate netlist
has emitted the 1000-record UART log.

The full-SoC physical implementation was completed and is clean:

- route: DRC 0, antenna 0 (9 rounds)
- final report at 12 ns: setup +0.071 ns, hold +0.346 ns, TNS 0
- GDS: 443,907,878 bytes, 12 SRAM macros + 25 ROM banks, all 25 bank GDS cells
  matched (the earlier CPU-top GDS had empty bank frames)

The routed gate netlist does not boot. The storage adapter
`student_mini_cpu_sram_32x1024` is explicitly marked `PROVISIONAL`,
`whole_core_equivalence=false` and `physical_flow_ready=false` in
`map_student_mini_cpu_storage.py`. The RTL caches and register file read
asynchronously, while the OpenRAM macro registers `dout1` on `negedge clk1`;
the wrapper does not add a matching read pipeline. The gate netlist therefore
never reaches the first UART character (expected at cycle 4150).

Consequences:

- `release-entry.json` is now `HOLD`, `candidate_gate_1000=false`,
  `promote=false`.
- The valid evidence is RTL 1000/1000 and 12/12 Nano, plus the full-SoC
  physical route/GDS report.
- A routed 1000-record UART log requires a functional, gate-equivalent storage
  mapping (read pipeline matching the RTL) and a re-synthesis/re-route.

Evidence: `physical/fullsoc_physical_results.json`.
