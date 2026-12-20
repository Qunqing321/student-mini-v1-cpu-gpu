# Canonical 10 ns CPU top latency cuts and routed-gate replay contract（2026-12-17）

## 1. Canonical top is the post-cut top

The canonical mapped top `build/top_final.v` (SHA-256
`61fae7826ea8a187a77044acdb06fa795c14851279d8ad6025fdc05ecaeeb32a`) is
byte-identical to the delivered baseline canonical top
(`physical/cpu/top/6_final.v.gz` decompressed). It intentionally contains two
timing-foundation cut boundaries introduced by the baseline CPU scripts:

1. `rom_request_boundary` (`sources/scripts/student_mini_cpu_rom_request_cut.py`):
   captures the ROM request address and acknowledges after a **two-edge,
   2-cycle ROM read** (`read_latency_cycles=2`). The bank selector
   `mini_rom_bank_q` is registered from that captured address, so the 25 banks
   must **register their `data` outputs** on `sys_clk` (like the delivered
   baseline banks and candidate physical bank abstracts with clocked LIB
   timing). Combinational banks misalign data vs selector by one cycle; the
   current 0-flop ORFS `nanosw` bank directory is a later 2026-12-12 rerun
   overwrite, not the 300x300 registered banks used for top physical signoff
   (see `candidate_bank_netlist_provenance.md`).
2. `dfi_output_boundary` (`sources/scripts/student_mini_cpu_dfi_cut.py`):
   registers the complete **169-bit DFI output tuple** once
   (`dfi_output_latency_cycles=1`; 168 flops survived synthesis because one bit
   is constant/optimized, verified by machine check of the netlist).

The original baseline receipts call this a **latency-changed** candidate:
`cycle_equivalence=false`, `performance_eligible=false`,
`read_latency_cycles=2`, `dfi_output_latency_cycles=1`. The baseline verified
it with its own SDRAM memory environment and a latency-aware transcript
comparison (payload/status/selection/primitive and Nano token states equal;
raw hardware counters retained separately), not with a strict fixed-cycle
trace replay.

## 2. Consequence for fixed-trace replay

The pre-cut boundary port trace
`nanosw-boundary-ref-trace/port-trace.txt` was recorded from the pre-cut RTL
boundary (`boundary_renamed.v`). Strict cycle-by-cycle comparison of the
post-cut routed `nanosw` top against that trace therefore shows deterministic
one-cycle DFI boundary differences even when the CPU executes the correct
firmware:

- `obj_nanosw10` build (routed top + the overwritten 25 combinational ORFS
  `nanosw` bank netlists + 12 SRAM macros + `sky130_clean_lib_nanosw.v` +
  `sram_sync_model.v`) on the 20k prefix:
  `checked=20000 mismatches=15873 first=1` (strict compare); decoded
  differences are DFI output transitions shifted by one cycle and the reset
  cycle idle/reset values of `dfi_output_boundary`.
- A latency-adjusted variant that compares DFI outputs against the previous
  cycle still cannot be used as a fixed-trace gate PASS because the 2-cycle ROM
  cut changes CPU timing relative to the pre-cut trace and the fixed input
  stream is not an independent memory environment.

These strict-trace mismatches combined two effects: the expected canonical
DFI cut latency and the later overwritten combinational bank netlists (which
misalign bank data/selector and prevent correct boot). They are diagnostic
only and retained under `/mnt/e/sram_routed_trace_replay/out_nanosw10_*`.
The corrected gate replay uses registered candidate banks reconstructed from
preserved `banks-nanosw-registered` (see below and
`candidate_bank_netlist_provenance.md`).

## 3. Correct routed-gate harness

The routed-gate functional verification uses the project's independent-memory
environment (`sources/scripts/student_mini_cpu_independent_memory.py` and
`student_mini_cpu_latency_replay.py`):

- `memory_env.v`: candidate SoC SDRAM memory environment extracted from
  `nanosw-bios/soc/gateware/sim.v`; its DFI request inputs come from the
  routed netlist's DFI outputs, and its read-data outputs drive the routed
  netlist's DFI inputs. The pre-cut reference CPU inside the environment is
  not connected to the routed UART transcript and does not drive the memory
  model.
- Wrapper instantiates:
  - actual: canonical ORFS `nanosw` routed top `6_final.v`
    (SHA-256 `e7853cb01295da04e15facc004bf34d1fdd579b207a893190618eb22541aea4a`)
    plus the 25 routed `nanosw` ROM bank `6_final.v` netlists;
  - `sky130_clean_lib_nanosw.v` (221-cell functional library) and
    `sram_sync_model.v` (zero-delay synchronous 12-macro model);
  - `cpu_memory_environment` with the candidate `sim_mem*.init` SDRAM images.
- Driver captures the routed top's UART stream (`serial_source_data/valid`)
  into `console.log` and stops on `STUDENT_CPU_COMPLETE count=1000` plus
  `STUDENT_NATIVE_CPU_COMPLETE`.
- Verification compares the resulting transcript against
  `nanosw-boundary-ref-trace/console.log` with
  `student_mini_cpu_latency_replay.compare_transcripts`: all non-counter
  fields of the 1000 `STUDENT_CPU` records and all Nano token states must
  match; raw `cycles/instructions/ibus/dbus/dma` counters are reported
  separately and are not claimed cycle-equivalent.

## 4. Current status

Independent-memory Verilator build for the routed `nanosw` top is running in
`/mnt/e/sram_routed_trace_replay/nanosw10_mem/` (`obj_nanosw10_mem`). The full
transcript replay is started after the build completes; until its 1000-record
console and latency-aware comparison complete, routed-gate signoff remains
**HOLD** and release status remains **HOLD**.
