# Phase 2 root-cause closure: original SRAM-macro mapped/routed netlist failure

> **历史归档说明（2026-12-18）**：本文件为 v2final 闭环前的历史过程/中间状态记录，其中的 HOLD / FAIL / in-progress / 待完成 仅为当时状态，不再代表当前交付。当前最终状态为 **PROMOTE**：v2final top/25 bank 物理签核 PASS，routed-gate weather 1000/1000 + q00..q11 12/12 sessions PASS，D.3 v2 五变体 PASS，D.5 v2final 30-window power PASS。最终口径见 `candidate_nano_sw_report.md`、`evidence_map.md`、`../release-entry.json`。


Date: 2026-12-17 (Asia/Shanghai)  
Status (historical 2026-12-17): diagnostic root cause confirmed for the old fullsoc object; superseded by 2026-12-18 v2final closure (`PROMOTE`, routed-gate weather 1000/1000 + q00..q11 12/12 PASS).

Chinese summary: 原始 SRAM-macro 布线网表 `fullsoc_6_final.v` 功能回放失败的两个独立根因已定位：  
(1) `sram.0.0/0.1.storage` 写数据 `din0[31:8]` 在布线网表中被常量 0 绑死，只有低 8 位有效；来源是 `mapped5_merged.v` 的 `sram_wrap.wdata` 只接 `wb_dat_w_i[7:0]`，上层 `full_soc_banked5.v` 把 128 位拼接 `.wdata({_0582_,_0579_,_0576_,_0573_})` 接到 32 位端口，Yosys 按 128→32 截断只留下 byte-lane 0。  
(2) SRAM macro 读地址又来自已经寄存过的 `sram_adr0` DFF 输出，而物理同步 macro 自身还会在 posedge 捕获读地址，形成比 RTL `sram[sram_adr0]` 多一拍的双重寄存。  
两项都必须修；只修任意一项仍在 cycle 4150 首次失配。把两项同时打到诊断副本 `mapped5_fixed.v` 后，在 physical synchronous macro model + combinational ROM bank model 下跑完 **134,101,816 cycles，0 mismatch，1000 条记录/11 个 Nano token 完全一致**（`mapped5_fixed.v` 是 Yosys 映射级网表，不含任何 `sky130_fd_sc_hd` 标准单元，因此该诊断回放不需要 clean cell library；clean cell library 用于原始 routed `fullsoc_6_final.v` 的重放）。但这是诊断补丁，**不是原始布线网表**，不能作为 routed gate PASS；原网表仍 FAIL，必须按第 5 节重新综合/布线/签核。

This supersedes the earlier coarse statement that the cause was only "the synchronous SRAM adapter read latency does not match the asynchronous RTL". That statement captured only R2 and missed R1 (write-data port truncation). Neither the Verilator harness nor the cleaned cell library nor the P3/Nano algorithm was the failing cause.

## 1. Original artifacts

| Artifact | Path | Bytes | SHA-256 |
|---|---|---:|---|
| Original routed fullsoc netlist | `E:/sram_routed_trace_replay/fullsoc_6_final.v` | 10,406,784 | `55bfeb338fab46facf3dac36f4906fb5b8bb708cf16e1ecb75e83c5e666321df` |
| Mapped5 source of routed netlist | `D:/student-mini-v1-cpu-gpu-build/nanosw-fullsoc/mapped5_merged.v` | 789,781 | `4f4885dc442c6ac2da5747abc8bc7391d21c4979cd38bc90f83fdd664e3086c1` |
| Source RTL/netlist with the broken SRAM wrapper instance | `D:/student-mini-v1-cpu-gpu-build/nanosw-fullsoc/full_soc_banked5.v` | 560,590 | `ff3e54e2250f783aeb9dcc4af2fa4bdc2392c7886f261faa02df33a773d7f143` |
| Clean functional cell library (173 cells, used for routed fullsoc replay) | `E:/sram_routed_trace_replay/sky130_clean_lib_fullsoc.v` | 136,876 | `bd8163ab52dae65cc685a113aab6ff57ada2c6ebd48190925470286672413222` |
| Physical synchronous macro model | `E:/sram_routed_trace_replay/sram_sync_model.v` | 1,416 | `c66e7d3a0cee49a330f725fbb401850c7b198464aedc19436f4a3c64932aaea3` |
| Reference full trace | `D:/student-mini-v1-cpu-gpu-build/nanosw-boundary-ref-trace/port-trace.txt` | 96,685,892 | `0dfddf5f962e2b39cc57ed713a6b9088db0955f3f51c60a853a745d457b7e8cd` |

Original routed/mapped5 replay under the same clean-cell-lib + physical sync-macro + combinational-bank model:
`out_mapped5_sync` checked **99,999** cycles, **95,850** mismatches, first mismatch at **cycle 4150** (the first expected UART newline byte; observed UART bytes = 0). This is the same first failure as the original routed `fullsoc_6_final.v` replay and the gatesim comparator.

## 2. Static defect R1: SRAM write-data upper 24 bits tied low

`mapped5_merged.v` line 5243 (actual original line):

```verilog
assign \sram_wrap.wdata  = build_soc_coursesimsoc_ram_we[0] ? { 24'h000000, \boundary_litex_wishbone_csr_bridge.wb_dat_w_i [7:0] } : 32'hxxxxxxxx;
```

This came from `full_soc_banked5.v`:

```verilog
sram_2048x32_sync sram_wrap (
    .clk(sys_clk),
    .waddr(build_soc_coursesimsoc_coursesimsoc_ram_bus_adr[10:0]),
    .wdata({_0582_, _0579_, _0576_, _0573_}),  // 4 x 32 = 128 bits into a 32-bit port
    .wmask(build_soc_coursesimsoc_ram_we[3:0]),
    .raddr(sram_adr0), .ren(1'b1), .rdata(sram_rdata));
```

`_0582_`, `_0579_`, `_0576_`, `_0573_` were four per-byte-lane write vectors (only lanes 0/1/2/3 respectively carry `ram_bus_dat_w[7:0]/[15:8]/[23:16]/[31:24]`). Connecting the 128-bit concatenation to the 32-bit `wdata` port caused Yosys to truncate it:

`D:/student-mini-v1-cpu-gpu-build/nanosw-fullsoc/map_storage5.log` line 202:

```
Warning: Resizing cell port cpu_student_mini_physical_top_asic.sram_wrap.wdata from 128 bits to 32 bits.
```

The low 32 bits selected are `_0573_`, which is only `{24'h000000, ram_bus_dat_w[7:0]}` gated by `ram_we[0]`. The other three byte lanes' data (`_0576_`, `_0579_`, `_0582_`) never reach the SRAM data bus, so the upper lane enables still exist in `wmask` while their write data is constant zero. In the routed `fullsoc_6_final.v`, this survives as direct constant tie-offs at both system SRAM macros:

- `\sram.0.0.storage`: `.din0[31:8]` (24 bits) are each driven by a `sky130_fd_sc_hd__conb_1` `.LO(...)` constant-0 cell; `.din0[7:0]` are real logic nets (0 of 8 constant-0).
- `\sram.0.1.storage`: identical: 24/24 upper bits tied constant-0, 0/8 lower bits constant-0.

Concrete failure: at cycle 3468 the CPU executes `sw ra,12(sp)` intending to store `0x0000133c` to address `0x3d7`. The original mapped macro receives only `0x0000003c` (probe `probe_sram_orig.log`: macro at address 983/0x3d7 becomes `0000003c`), while the passing reference/flopmap model has `0000133c` (`probe_sram_flopmap.log`). The later `lw ra,12(sp)` returns a corrupted value, PC goes to 0, the boot loop never reaches UART (first port mismatch cycle 4150).

## 3. Static defect R2: SRAM read address is registered twice

RTL memory behavior (`full_soc_banked6.v` fixed reference/flopmap):

```verilog
always @(posedge sys_clk) sram_adr0 <= bus_adr[10:0];
assign ram_bus_dat_r = sram[sram_adr0];   // combinational read from registered address
```

Mapped5/routed implementation instead feeds the already-registered `sram_adr0` into a synchronous SRAM macro whose own read port captures `addr1` on posedge clk1 and outputs on negedge clk1:

- `mapped5_merged.v` line 8854: `always @(posedge sys_clk) sram_adr0 <= build_soc_coursesimsoc_coursesimsoc_ram_bus_adr[10:0];`
- `mapped5_merged.v` lines 10485 and 10494: `.read_address(sram_adr0[9:0])` for both `sram.0.0` and `sram.0.1`.
- Routed `fullsoc_6_final.v`: tracing `.addr1` of both `\sram.0.0.storage` and `\sram.0.1.storage` through the non-inverting buffer chain reaches the Q outputs of the `sram_adr0[9:0]$_DFF_P_` flip-flops for all 10/10 bits of each macro. This is confirmed by `report/measurements/phase2_root_cause/routed_sram_static_check.json`.

Thus the read path has two register stages (`sram_adr0` DFF + synchronous macro posedge capture) where the RTL has one (`sram_adr0` DFF + combinational read). Feeding the macro read address directly from `bus_adr` removes the redundant stage (macro's posedge capture then corresponds to the one RTL `sram_adr0` register). The bank-select bit (`sram_adr0[10]`, line 8846) remains registered as in RTL; only the 10-bit within-macro read address `[9:0]` is rerouted to `bus_adr[9:0]` in the diagnostic patch.

## 4. Diagnostic ablation: both defects are necessary

All runs below use the same trace, physical synchronous macro model, and combinational `banks-nanosw` behavioral ROM banks (the routed candidate `student_mini_cpu_rom_bank_00/nanosw/6_final.v` contains 3,451 combinational standard cells and **0** flip-flops, matching the combinational bank model). `mapped5_fixed.v` is a mapped behavioral netlist with 0 `sky130_fd_sc_hd` cell instances, so these runs do not use the clean 173-cell library; that library is used for the original routed `fullsoc_6_final.v` replay.

| Variant | Change applied to `mapped5_merged.v` | Trace length | Result | First mismatch |
|---|---|---:|---|---:|
| Original mapped5 | none | 100k prefix | `checked=99999 mismatches=95850` | 4150 |
| R1 only | full 32-bit write data (`ram_bus_dat_w`) | 20k prefix | `checked=20000 mismatches=15851` | 4150 |
| R2 only | macro read address from `bus_adr[9:0]` | 20k prefix | `checked=20000 mismatches=15851` | 4150 |
| R1 + R2 diagnostic | both changes (`mapped5_fixed.v`) | 100k prefix | `checked=99999 mismatches=0` | none |
| R1 + R2 diagnostic | both changes (`mapped5_fixed.v`) | 2,000,001 prefix | `checked=2000000 mismatches=0` | none |
| R1 + R2 diagnostic | both changes (`mapped5_fixed.v`) | full 134,101,816 | **`checked=134101816 mismatches=0`**, `cpu=1 native=1` | none |

Full diagnostic run (`out_mapped5_fixed_full`) also produced `mismatch.log` size **0** and all 11 expected weather Nano tokens in order:

`[67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]` (steps 0..10; see `mapped5_fixed_full_tokens.txt`).

The exact functional diff from original `mapped5_merged.v` (SHA `4f4885dc...`) to diagnostic `mapped5_fixed.v` (SHA `e33c586f...`, LF-normalized) is three lines, recorded in `mapped5_fixed_functional.diff`:

```diff
@@ line 5243 @@
-  assign \sram_wrap.wdata  = build_soc_coursesimsoc_ram_we[0] ? { 24'h000000, \boundary_litex_wishbone_csr_bridge.wb_dat_w_i [7:0] } : 32'hxxxxxxxx;
+  assign \sram_wrap.wdata  = build_soc_coursesimsoc_coursesimsoc_ram_bus_dat_w;
@@ lines 10485, 10494 (sram.0.0 and sram.0.1) @@
-    .read_address(sram_adr0[9:0]),
+    .read_address(build_soc_coursesimsoc_coursesimsoc_ram_bus_adr[9:0]),
```

Interpretation: the P3/Nano logic and the rest of the mapped5/routed structure are functionally correct once these two SRAM mapping defects are removed; the observed tapeout failure was caused by the SRAM wrapper instantiation/mapping, not by the optimization or by the replay harness.

## 5. Why the original candidate is still HOLD and what is required to close it

`mapped5_fixed.v` is a **diagnostic patch**; it is not the routed netlist, has no routed GDS/STA/DRC/antenna/PSM signoff, and cannot be substituted for the original `fullsoc_6_final.v`. The original routed artifact (SHA `55bfeb...`) still contains R1 and R2 and still fails at cycle 4150. Therefore:

- `candidate_gate_1000=false`; `promote=false`; status remains `HOLD`.
- Original D.2 / A2 routed / A3.5 routed evidence remain missing/failed; do not mark PASS from this diagnostic.

Required re-closure for a future genuine version:

1. Fix the source RTL/memory-mapping wrapper so the complete 32-bit `ram_bus_dat_w` reaches the SRAM macro write-data port with matching port width (eliminate the 128→32 truncation and the byte-lane-only assignment).
2. Eliminate the double registration on the synchronous SRAM read path: feed the macro read address from the unregistered `bus_adr` (or change the RTL/macro interface consistently and re-measure cycle counts).
3. Re-run the full functional trace on the corrected mapped netlist first; then re-synthesize and re-route fullsoc, regenerate `6_final.v`, `6_final.gds`, `6_final.sdc`, SPEF, and all report/DRC/antenna/PSM outputs with new hashes/version binding, and re-run the complete 134,101,816-cycle replay plus 1000-record and 12-Nano routed proofs. Only then may HOLD/`candidate_gate_1000`/`promote`/D.2/A2/A3.5 be revisited.

## 6. Evidence files in this report package

Under `report/measurements/phase2_root_cause/`:

- `routed_sram_static_check.json` — machine-checked static proof of R1 (24/24 upper din0 bits tied low per macro) and R2 (10/10 addr1 bits sourced from `sram_adr0` DFFs per macro) on `fullsoc_6_final.v`.
- `mapped5_fixed_functional.diff` — three-line diagnostic patch diff and input/output SHA-256.
- `mapped5_fixed_full_run.log`, `mapped5_fixed_full_console.log`, `mapped5_fixed_full_mismatch.log` (empty), `mapped5_fixed_full_tokens.txt` — full 134,101,816-cycle diagnostic pass.
- `mapped5_fixed_100k_run.log`, `mapped5_fixed_2m_run.log` — shorter diagnostic prefix passes.
- `mapped5_orig_100k_run.log`, `mapped5_orig_100k_mismatch_head.txt` — original mapped5 failure (first 4150).
- `mapped5_wdata_only_20k_run.log` / `mapped5_wdata_only_20k_mismatch_head.txt` — R1-only ablation fails at 4150.
- `mapped5_addr_only_20k_run.log` / `mapped5_addr_only_20k_mismatch_head.txt` — R2-only ablation fails at 4150.
- `probe_sram_orig.log`, `probe_sram_flopmap.log` — macro/address probe showing `0000003c` vs `0000133c` after `sw ra,12(sp)`.
- `probe_datacache_orig.log`, `probe_datacache_flopmap.log` — data-cache write/read probe around cycles 3458–3605.
- `report/measurements/phase2_root_cause_sram_mapping.json` — machine-readable summary with all paths, sizes, SHA-256 values, and ablation results.
- `report/scripts/check_routed_sram_mapping.py` — reproducible static checker for `fullsoc_6_final.v`.
