# [HISTORICAL] Correction: routed-gate CPU evidence（历史纠正记录）

> **HISTORICAL（2026-12-15 至 2026-12-17 历史过程记录，不参与当前 v2final 评分证据）**：本文中的 `HOLD` / `promote=false` / “No routed 1000-record UART log exists yet” / 旧 12 ns fullsoc GDS 数字（443,907,878 bytes 等）/ 旧 routed flopmap 结果均只描述当时状态，已被 2026-12-18 v2final 完整物理闭环取代。当前交付与评分证据以 `candidate_nano_sw_report.md`、`release-entry.json`、`VERSION_BINDING.md` 为准。

> **最终状态提示（2026-12-18）**：以下为 2026-12-15 至 2026-12-17 的历史纠正过程，其中 `HOLD` / `promote=false` / “No routed 1000-record UART log exists yet” 等只描述当时状态。当前交付已由 **v2final 完整物理闭环**取代：`status=PROMOTE`，v2final top + 25 registered banks 签核 PASS，routed-gate weather 1000/1000 records（0 payload mismatch、11/11 tokens）与 q00..q11 12/12 sessions（12,000 records、0 mismatch、tokens exact）均 PASS。请看 `candidate_nano_sw_report.md` 与 `STATUS_ADDENDUM.md` 文末。

The earlier `gate_1000` claim was not a gate-netlist result. `gate_1000_results.json`
and `nanosw-boundary-ref-trace/console.log` are produced by the **RTL boundary
replay** with the reference SoC SDRAM model. No mapped or routed gate netlist
has emitted the 1000-record UART log.

The full-SoC physical implementation was completed and is clean:

- route: DRC 0, antenna 0 (9 rounds)
- final report at 12 ns: setup +0.071 ns, hold +0.346 ns, TNS 0
- GDS: 443,907,878 bytes, 12 SRAM macros + 25 ROM banks, all 25 bank GDS cells
  matched (direct KLayout audit 2026-12-17: the packaged CPU-top GDS contains all 25 populated 300x300 um bank cells and 25 placed instances; the earlier empty-frame note was stale)

The old routed gate netlist does not boot, and still remains FAIL. **Correction
(2026-12-17):** this was caused by two ad-hoc wiring bugs in the provisional
`sram_wrap` of `full_soc_banked5.v`/`mapped5_merged.v`, not by synchronous SRAM
macros being inherently non-gate-functional:

1. `sram_wrap.wdata` truncated four 32-bit shifted values into the low byte;
2. both SRAM instances read from the already-registered `sram_adr0[9:0]`,
   adding one extra cycle.

The truncated store data corrupted stack/return values and the netlist failed
around cycle 4150. After fixing only those two bugs, the corrected generic
mapped netlist passed the full 134,101,816-cycle trace with 1000/1000 records,
0 mismatches and exact weather Nano tokens; see
`report/measurements/mapped5_fixed_gate_replay.md` and
`fullsoc/mapped5_fixed_replay_summary.json`.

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
No routed 1000-record UART log exists. (The SRAM-adapter root-cause claim in this
section was corrected on 2026-12-17; see the sixth update below.)

## Sixth update (2026-12-17): canonical 10 ns top and corrected mapped replay

- The canonical mapped top `top_final.v` (SHA-256 `61fae782...`) has the correct
  12-macro SRAM wiring and is byte-identical to the baseline canonical top; the
  ad-hoc `sram_wrap` bugs are not present there.
- The canonical `nanosw` 10 ns routed top has physical PASS: setup +0.290046 ns,
  hold +0.202292 ns, Fmax 102.987 MHz, DRC 0, antenna 0.
- The corrected generic mapped netlist (`mapped5_fixed.v`) completed the full
  134,101,816-cycle trace: 1000/1000 CPU records, 0 mismatches, 11/11 weather
  Nano tokens exact. This is mapping-level gate evidence (`is_routed_gate=false`),
  not a routed signoff.
- The canonical 10 ns routed top gate replay build/run is in progress separately
  (`/mnt/e/sram_routed_trace_replay/obj_nanosw10`). Release stays HOLD until the
  routed gate log is complete. See `report/measurements/mapped5_fixed_gate_replay.md`.

## Seventh update (2026-12-17): firmware/evidence v2 rebind

- Root cause of canonical routed-top boot failure with original v1 BIOS
  (`45157020...`): synthesized top has no sticky UART TX-pending flop and exposes
  a level `uart_irq`, while v1 enables TX IRQ permanently. v2 workaround BIOS
  (`ef145c32...`, 12,428 words) gates TX enable like baseline-official firmware;
  object diff shows only `libbase/uart.o` + relinked BIOS changed
  (`firmware_workaround/object_diff.json`).
- All RTL / Nano12 / boundary evidence was rebound to v2 by rerunning unchanged
  `VexRiscv_Full_4k` RTL with the v2 BIOS (`sim.v` ROM depth expanded to 12,800
  words): 12/12 sessions ×1000 records with 0 mismatches and exact tokens;
  1000-record weather replay 0 mismatches + 11/11 tokens. Metrics change only
  slightly (e.g. weather Nano 9,530,542 -> 9,530,424 cycles; P3 mean 45,167.57
  -> 45,167.45). Evidence files, `results.json`, `release-entry.json`,
  `promotion.json`, `version_binding.json` now carry v2 hashes and
  `firmware_rebind` blocks; v1 transcripts are superseded/historical only.
- D.3 ablation logs and D.5 power activity windows remain v1-BIOS historical
  measurements and are explicitly disclosed (not rerun for v2). Routed-gate
  weather + q00..q11 v2 sessions are still pending; release remains HOLD,
  `candidate_gate_1000=false`, `promote=false`.

## 2026-12-18 v2final 完整物理闭环（最终更新）

## 2026-12-18 v2final 完整物理闭环（最终状态）

- 新签核对象：v2final top netlist `bf20c2f478c4d75166674f5c43c8462cb06cd4bc954da990552443adeed1ac15`，GDS `b1597800ffb1f673c32d2a146df4e53326165c07b7bc1fab73fc3a38f333e63e`；25 个 v2final registered banks（300×300/met4/density 0.25）全部重做。
- 物理：top setup +0.759638 ns / hold +0.254039 ns / Fmax 108.22 MHz / DRC 0 / antenna 0 / PSM clean；banks 25/25 DRC 0、antenna 0、min setup +1.861 ns、min hold +3.129 ns；banks 功能 sweep 12,800 words 0 mismatch。
- 功能：v2final routed-gate weather 1000/1000 records、11/11 tokens；q00..q11 12/12 sessions、12,000 records、0 payload mismatch、tokens exact；A2 四格 PASS。
- D.5：v2final top+bank 30-seed activity power 30-record PASS；P1/P2/P3 184.662/186.218/177.363 mW；annotation min 98.6267%。
- Release：`status=PROMOTE`，全部 gates true，`promote=true`。旧 v1canonical top/bank 证据与旧 legacy bank power 披露被 v2final 完整闭环取代，旧文件只在 git 历史保留。