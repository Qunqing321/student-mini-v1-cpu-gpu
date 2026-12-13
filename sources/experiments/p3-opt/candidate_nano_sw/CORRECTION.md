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

## Second attempt: golden boundary RTL flop-mapped

To remove the SRAM read-latency mismatch, the golden boundary RTL
(`nanosw-boundary-trace/boundary_renamed.v`) was memory-mapped to flops and
constant ROM logic. It boots and prints the LiteX banner; the Verilator log
reached 226 records before the run was stopped. However:

- 10 records (ordinals 110-119) return `status=2` BAD_LENGTH. The flopmap loses
  the RTL memory initialization/ROM initial state; Verilator starts the flop
  memories at 0.
- The mapped netlist is 495,099 cells (216,185 enable-flops). Its cache/ROM
  read muxes do not converge in global placement: GPL overflow 0.37 after 2810
  iterations at a 12 x 10 mm die and 0.20 density.

Partial log: `fullsoc/boundary_gate_partial_226_records.log`.

Neither mapping can produce a valid routed 1000-record UART. A proper
synchronous-memory RTL adaptation (explicit read pipeline/valid, preserved
initial state) and re-measured cycles are required.

## Third attempt: async combinational ROM banks + flop caches

The 25 ROM banks were rebuilt as **combinational 500x500 macros** and the
boundary RTL was re-integrated with async bank reads, flop caches and flop data
memory. This netlist **boots** and prints the LiteX banner. It also fixes the
CSR constant-ROM mapping explicitly. However, it still reproduces the exact
10-record failure block:

- records 110–119: `status=2` BAD_LENGTH, about 1000 cycles each
- all other checked records are `status=0`
- partial log: `fullsoc/boundary_banked_gate_partial_149_records.log`

This shows the failure is not the ROM read or the CSR initialization. It is a
DMA/read-after-write group where the gate DUT's external SDRAM writes are not
visible to the reference-SoC co-simulation. A trace-driven replay (rddata
driven from the recorded RTL trace) is needed to separate gate logic from
reference-SDRAM divergence; the Verilator trace harness was built, but the
long replay was repeatedly killed by WSL distro restarts.

The boundary-banked route reached `3_4_place_resized.odb`; the custom met4 PDN
passed. Detailed place/CTS/route were killed by repeated WSL init restarts.
No routed 1000-record UART log exists.

## Fourth attempt: larger die / relaxed density

A 16 x 14 mm die, 0.15 placement density and 1500 um bank pitch removed the
local congestion and let CTS complete, but `do-5_1_grt` still peaked at
**23.94 GB** and was OOM-killed (Error 247) on the 23 GB machine. The global
router memory is a floor of the 150k-flop cache/data-memory mapping, not a
die-area problem.

The GPU `student_mini` simulations and the CPU route did run concurrently; the
blocker is RAM for GRT, not CPU/GPU contention.

Consequence: on this 23 GB machine the flop-cache full-SoC cannot be routed.
A >=32 GB machine (or a gate-equivalent async cache macro / synchronous-memory
RTL adaptation) is required before a routed 1000-record UART can be produced.

## Memory limits of the remaining path

The user asked whether GPU and CPU can run at once. They can: the GPU
`student_mini` simulations (~0.2 GB, 2 cores each) and the CPU OpenROAD route
ran together for hours. The real blocker is RAM, not contention:

- `do-5_1_grt` peaks at **23.94 GB** even on a 16 x 14 mm die at 0.15 density;
  the 23 GB machine OOM-kills it (Error 247).
- The Verilator trace harness on the **mapped** 380k-cell netlist peaks at
  **22.55 GB** during elaboration; the 23 GB machine thrashes/OOMs.
- The generic flopmap trace harness builds in ~7 GB, but its replay speed is
  ~1.9k cycles/s, about 20 h for the full 134M-cycle trace.

So both the routed netlist and the mapped trace replay need a **>=32 GB**
machine. The generic trace replay is possible on this machine but takes about a
day. No routed 1000-record UART log exists yet.

## Fifth attempt: 30 GB WSL

The host has 32 GB; `.wslconfig` was raised from 24 GB to **30 GB** (swap 12 GB).
The 5_1 GRT was retried:

- 30 congestion iterations: peak **29.8 GB**, still OOM (Error 247)
- 5 congestion iterations: `GRT-0116`, route guides congested
- bypassing the ORFS GRT check and calling `detailed_route` directly:
  `DRT-0352 Input route guides are congested`

The DRT refuses the congested guide. On a 32 GB host the flop-cache
full-SoC cannot be globally routed. A 64 GB host, an async-read cache macro, or
a synchronous-memory RTL adaptation (with re-measured cycles) is required.
No routed 1000-record UART log exists.
