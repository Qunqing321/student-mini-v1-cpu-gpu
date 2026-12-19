# GPU re-implementation and re-sign-off — status

This is the isolated re-sign-off in `D:\student-mini-v1-gpu-resign`.  The
source package `D:\student-mini-v1-cpu-gpu` and the CPU build tree are read-only
inputs and were not modified.

## 2026-12-19 官方 latency-2 全芯片重新签核（最新）

本工作区按官方 latency-2 raw-boundary（`project-banked.v`）与权威 GPU fault wrapper
`integration/student-mini/gpu_fault_physical_top.sv` 完成最新物理实现与全芯片签核；以下只列实测证据。

### 物理实现与全芯片 10 ns STA

- top（wide config `top-config-wide`）：run `0bd83ac5a5f70e1306ddd7d01a3c11959801083c2fc5115b6f9e8c4e245a1905`，
  result `/mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-0bd83ac5a5f70e13`，
  `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`，DRC 0、antenna 0，4 macros / 16442 signal pins audit pass。
- q0：run `d451f828f1b9c90801d9722a53eb3855a4eda0e236433f8c33dda3e16661818f`，
  result `work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-final-c863e9f38d0713b6`，
  `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`，DRC 0、antenna 0，8 macros。
- q1：run `1917caf721293cfc049bed7f9ab9b0adfe22cda3521a6a4afd4cd2c63befd0fa`（`--resume-antenna`），
  result `work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-35f0066d46ff759a`，
  `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`，DRC 0、antenna 0，8 macros。最终物理库是在 pass8 路由上保留
  `buffer_r[35]` 时钟 skew cell，并对 `data_slice[5] ... macro_rdata[62]` 与 `net62318` 两条宏读数据
  路径添加 GCell 对齐的 met1–met4 直连 guide 走廊后 fresh DRT 重布；最终 `6_final.v` SHA-256
  `a7e0e25fc9f6dec4314247385373c9916955bdc8568a1e7f0deda0a33535a1e7`。修复前 pass8 路由因这两条 net
  的寄生电容退化（`0.0966→0.4195 pF`、`0.0253→0.3751 pF`）出现 19 条 setup 失败（worst `-2.687 ns`），
  未作为最终签核结果。
- q2：run `8a51a85eff141b9e290d8775ce2aba40466b16c6153a25b7c661b1725e071fe7`，
  result `work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-final-9e4cc74b5dbf4d0a`，
  `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`，DRC 0、antenna 0，17 macros。
- q3：run `3050f1ae9b32d77f8e353dc5dc5d0d299c11a7252f36f44cef8e9c7888993b33`，
  result `work/orfs/results/sky130hd/vortex_physical_top_q3/student-mini-gpu-block-final-267adda3ab6e476a`，
  `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`，DRC 0、antenna 0，4 macros。
- 全芯片 10 ns STA（`scripts/run_student_mini_gpu_fullchip_sta.py`，绑定上述 top + q0..q3 的最终
  `6_final.{v,spef,sdc}` 与 4 个 SRAM library）：
  - completion：`work/signoff/fullchip-sta/5df515c64b0922521c1e460eb874eed2afc8fb0d0f5a293365ed46294e651888/completion.json`，
    状态 **`GPU_FULLCHIP_SIGNOFF_PASS`**；
  - **setup WNS = +0.020 ns，TNS = 0.000 ns；hold WNS = +0.055 ns，TNS = 0.000 ns**（10 ns 时钟）；
  - 使用 `fullchip_fixed.sdc`（对虚拟 `io_clock` 追加 `set_clock_latency 4.5`）；报告
    `fullchip.rpt`，日志 `sta.log`；elapsed `412.94 s`，peak RSS `3,609,427,968 B`；
    24 个绑定输入 SHA-256 校验通过。

### Gate-level replay 与功耗（官方 latency-2 final views）

- 重放引擎：在保持参考 `gatesim` 引擎零延迟事件语义、逐周期输出比较、race 计数、macro 模型与访问计数完全一致的前提下，编译了紧凑重放引擎 `gatesim_fast2`（完整 latency-2 replay 使用，SHA-256 `b50d91e17ae3f8b195727ed9c7f44443f98afaf39d9fb929c65d4d8a4092951f`，源码副本 `work/optimization/official_latency2_evidence/gate/gatesim_fast2.cpp`）：
  加载时把 `355,437 / 658,708` 个 unary identity/inverter 门折叠为每 net 的 source+parity alias，并把纯时钟树折叠为 `clk_i` 极性（每个时钟沿只触发预计算的低/高沿 flop 与 macro clock 事件）；原程序 `nets=767157, elements=658708, flops=105416, macros=37` 压缩为 `nets=411720, elements=303271, flops=105416, macros=37`，net value 位打包、fanout metadata 内联前两级 fanout/ffan，最后两级用 20/17-bit sentinel 与 overflow 列表；不产生 SAIF/toggle 计数。
- Nano RTL 调度根因修正：Nano gate replay 首轮在 q00..q11 于 cycle 66117–67054 出现相同数据位段 mismatch（首错 q00 cycle 66435 bits 924..1243，均为同地址 cache line writeback 数据的低 320 bit）。根因是 OpenRAM behavioral model 的 Verilator 调度语义：同一 macro 同一时钟沿对同一地址同时发生 read/write 时，read 端口在 active 区域先捕获写前（old）memory 值，而最初的紧凑/参考引擎 `process_edge()` 先执行 write 再执行 read，读到了 new 值。仅在 `process_edge()` 中把 macro read 事件调整到 write 事件之前（`gatesim_fast3`，SHA-256 `fdb31cb6b50d927e12b8a71e26cdddadbcbdac1b8275be3c6dfe0c8108b8c167`，源码副本 `work/optimization/official_latency2_evidence/gate/gatesim_fast.cpp`），其余门级/宏模型/检查逻辑不变；q00 prefix 66k/200k 与全部 12 题完整 replay 均转 exact。
- 引擎等价性交叉验证：对参考引擎已完成并保存 `gatesim.json` 的全部 `33/33` 个 canonical 官方 latency-2 样本重放（30 candidate + 3 baseline，合计 `3451768` cycles）分别用 `gatesim_fast2` 与 `gatesim_fast3` 重跑并逐字段比较：`cycles`、`checked_cycles`、`mismatched_cycles`（全 0）、`races`（全 0）、`macro_read_write_conflicts`、`windows`、`macro_reads`、`macro_writes` 全部一致，`failures=0`。汇总：`work/optimization/official_latency2_evidence/gate/replay_engine_validation.json` 与 `replay_engine_nano_validation.json`。
- 完整 `1000×2` gate-level replay（官方 latency-2 final views，2026-12-19 实测完成，引擎 `gatesim_fast2`）：
  - baseline **1000/1000** + candidate **1000/1000** 共 **2000/2000** 全部精确；`mismatched_cycles=0`、`races=0`；
  - 累计 cycles `284412526`（baseline `167784943` + candidate `116627583`），累计 checked cycles `284396526`；candidate checked cycles 范围 `27976–306996`，baseline checked cycles 范围 `28134–365114`；
  - 2000 条源 trace 的 `record.json` 全部 `complete=true, exit_code=0`，输出 bits 与 golden `1000×2` 逐条一致（`outputs_match_golden_count=2000/2000`）；六个 `[0:1]→[1:0]` memory 握手端口交换与“无端口删除”检查 `2000/2000`；源 trace SHA-256 校验 `2000/2000`（读取 `2110273917` byte）；
  - 每个 trace 的 `replay_record.json` 记录 original/adapted trace SHA、端口交换列表、engine SHA、原始/压缩计数与窗口统计；汇总：`work/optimization/official_latency2_evidence/gate/replay_full_summary.json` 与 `replay_full_verified_summary.json`。
- 完整 gate-level Nano `12/12` 题 replay（2026-12-19 实测完成，引擎 `gatesim_fast3`，修正 macro read-before-write 调度）：
  - q00..q11 全部精确：`mismatched_cycles=0`、`races=0`，累计 cycles `95290216`，累计 checked cycles `95290120`；
  - 12 条 candidate Nano RTL 端口 trace 逐周期全部输出 exact（含 host/memory 输出）；RTL 日志 `STUDENT_NATIVE_GPU_COMPLETE` 12/12；RTL 日志 token 与 `nano_rtl_summary.json` 期望 token 12/12 完全一致；
  - token 序列：q00: [23, 52, 109, 4]; q01: [23, 52, 109, 4]; q02: [23, 52, 109, 4]; q03: [67, 73, 58, 30, 68, 8, 4]；q04: [67, 73, 58, 30, 68, 8, 4]; q05: [67, 73, 58, 30, 68, 8, 4]; q06: [67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]；q07: [67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]; q08: [67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]; q09: [92, 16, 15, 8, 4]；q10: [92, 16, 15, 8, 4]; q11: [92, 16, 15, 8, 4]；
  - 汇总：`work/optimization/official_latency2_evidence/nano/nano_full_summary.json` 与 `nano_verified_summary.json`。
- 功耗（官方 latency-2 final views，OpenROAD `report_power` + exact gatesim SAIF；不估测缺失活动）：
  - q0..q3 block power（30 candidate workloads，block final ODB/SDC/SPEF + 从 exact replay 提取的 block SAIF；OpenRAM `internal_power` 剔除，保留 macro leakage 与引脚电容）：平均 block power **1004.229098 mW**，总 block energy **30.611542 mJ**；30×4 blocks 共 1,471,680 个未注释 pin 全部是物理 only `ANTENNA_*` diode，非天线未注释 pin 为 0（含二极管 pin annotation `96.345%`–97.713%）。汇总：`work/optimization/official_latency2_evidence/power/power30_cand_summary.json`。
  - top-level/glue power（同一 30 candidate workloads 的 canonical `window.saif` 在 `vortex_physical_top` 全层次 scope；top final ODB/SDC/SPEF，top view 含 1139 个顶层 buffer/inverter、4 个 block macro instance 与 fill/tap/diode physical cells；4 个 block abstract liberty 均无 `internal_power`/`leakage_power` group，故不重复计入 block 内部功耗）：平均 **1.208588 mW**（总 top energy **0.036841 mJ**），占 full-chip 平均功耗 **0.1202%**；每个 workload 未注释 pin 为 `91` 个物理 `ANTENNA_*` diode，非天线未注释 pin 为 0（含二极管 pin annotation 最小 `99.5703%`）；跨 `33` 个 top 视图 workload 共 `3003` 个未注释 pin 全部为 `ANTENNA_*` diode（非天线 `0`）。汇总：`work/optimization/official_latency2_evidence/power/power_top_summary.json` 与 `power_top_records.json`。
  - full-chip total（层次划分：q0..q3 block 内部功耗 + top-level/glue+顶层互连+block pin 电容功耗；block 内部不在 top ODB，block abstract liberty 无内部/漏电功耗 group 避免重复计数）：
    - 30 candidate workloads 平均 **1005.437686 mW**，总 energy **30.648382 mJ**（其中 blocks `1004.229098 mW` / `30.611542 mJ`，top/glue `1.208588 mW` / `0.036841 mJ`）；
    - 3 个 seed-01 workload 配对（ordinals `0/330/660`）：base full-chip 平均 **1005.130883 mW**、总 energy **4.053486 mJ**；candidate 平均 **1005.426726 mW**、总 energy **3.060451 mJ**；平均 power `+0.029%`（range `-0.019% .. +0.126%`），总 energy `-24.498%`（equal-weight mean `-17.184%`，range `-48.189% .. -1.613%`）；
    - 汇总：`work/optimization/official_latency2_evidence/power/power_fullchip_summary.json`（含 `power_paired3_record` 已有的 block-level paired3 对照）。
### 未完成 / HOLD（如实披露）

- 无未完成项：官方 latency-2 视图的 full `1000×2` gate-level replay、full `12/12` Nano gate-level replay、top-level/glue 与 full-chip total power 均已实测完成；先前 HOLD 全部关闭。
- 披露：完整 `1000×2` latency-2 重放使用经 `33/33` 参考引擎样本逐字段验证的紧凑引擎 `gatesim_fast2`（SHA-256 `b50d91e17ae3f8b195727ed9c7f44443f98afaf39d9fb929c65d4d8a4092951f`）；Nano 重放使用修正同沿 macro read/write 冲突顺序（read-before-write，与 Verilator OpenRAM 模型一致）的 `gatesim_fast3`（SHA-256 `fdb31cb6b50d927e12b8a71e26cdddadbcbdac1b8275be3c6dfe0c8108b8c167`，同样经 `33/33` 参考引擎样本逐字段验证）。两个引擎均省略 SAIF/toggle 计数；`gatesim_fast3` 的调度修正仅影响同 macro 同地址同沿冲突的 read 返回值，官方 latency-2 样本/完整输出不受影响，而 Nano 完整 trace 需要该修正。power 仅对 30 candidate workloads 与 3 个 seed-01 配对 workload 测量（block + top-level/glue 层次划分），不覆盖 1000 条 workload 的功耗；OpenRAM SRAM `internal_power` 因库模型无效被剔除，仅保留 macro leakage 与引脚电容。旧 Dec-15 latency-3 / 旧物理视图结果仅保留为历史诊断记录。所有证据副本位于 `work/optimization/official_latency2_evidence/`；`work/optimization/evidence.json` 与 `work/optimization/gate_power_evidence.json` 已写入更新后的 `official_latency2_resignoff`。

## Physical scope (historical, 2026-12-12)

Four quadrant blocks plus the hierarchical top are re-implemented with the
frozen partition netlists, SDC, IO constraints and macro placements.  The
OpenRAM macros are regenerated with the locked OpenRAM commit
`b2b069ce119d1488cbe6883b2240bceb5c7ce29a`; the baseline macro LEF/LIB/GDS
views are not present in the package.

| block | route | DRC | antenna | macro/PDN audit |
|---|---|---|---|---|
| q0_LL (final ECO: clock skew + bus upsizing) | **pass**: `work/runs/q0-final-eco/completion.json` | 0 | 0 (ECO; base 960 -> ... -> 0) | pass |
| q1_LR | pass (recovered ECO pass-1 route) | 0 | 2 -> 0 | pass |
| q2_UL (final ECO: bus upsizing + repeater) | **pass**: `work/runs/q2-final-eco/completion.json` | 0 | 0 (ECO; base 410 -> ... -> 0) | pass |
| q3_UR | pass | 0 | 0 | pass |
| top (vortex_physical_top, met5 clock ECO) | **pass**: `work/runs/top-final-eco/completion.json` | 0 | 0 | pass (4 macros, VDD/VSS) |

**Full-chip STA on the final promoted views — PASS at 10 ns:**
**setup +0.048 ns / TNS 0**, **hold +0.022 ns / TNS 0**
(`work/runs/top-fullchip-sta-signoff.{log,rpt}`).  The final views are:

- top: `work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-top-eco`
- q0: `work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-final-q0-eco`
- q1: `work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-3b5e548feab6024f`
- q2: `work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-final-q2-eco`
- q3: `work/orfs/results/sky130hd/vortex_physical_top_q3/student-mini-gpu-block-final-36cd905a95977457`

The timing closure path was: (1) route the top q0 clock net on met5 and the
shared q1/q2/q3 clock net on track-aligned met5; (2) remove the q0 SRAM clock
delay chain in two steps and upsize its dcache read bus; (3) upsize the q2
icache bus and insert one mid-net repeater.  All ECO routes are DRC 0 /
antenna 0 and the block audits pass.  The q0-timing placement is kept as an
alternative route-stage PASS (`work/runs/q0-timing/completion.json`), but its
r2r is worse and it is not the sign-off view.

**Sign-off conclusion**

- Physical implementation: **PASS** for all four blocks and the top.  The
  final q0, q2 and top completions plus q1/q3 are
  `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`; every selected database has DRC 0,
  antenna 0 and a passing macro/PDN audit.
- Full-chip timing: **PASS**: setup +0.048 ns / TNS 0, hold +0.022 ns / TNS 0.
- 30-workload power: **COMPLETE** on the final ECO views: 30/30 SAIFs,
  average **1179.81 mW** vs **1263.79 mW** baseline over 27 comparable
  packaged workloads (**-6.64%**); q0/q2 were re-measured after the ECOs.
- Protocol MINI-31/32/33: **PASS** on the rebuilt GPU RTL: 90/90 records
  (`P1/P2/P3-MINI-31/32/33`, seeds 1..10) pass all three counter classes with
  bit-exact output and the required stall/hold/reset-reissue witnesses
  (`build/student-mini/gpu-protocol-results/c9c5fbcc.../completion.json`,
  status `GPU_PROTOCOL_QUALIFICATION_PASS`).
- GPU Nano (SimX): **PASS**: all 12 frozen questions executed on the GPU
  target and joined to the validation-selected PTQ model, with the exact
  expected token streams (`work/nano-gpu-summary.json`,
  `GPU_NANO_SESSIONS_PASS`).
- Gate-level replay (and gate-level Nano): **HOLD** — the fetch path was
  recovered on 2026-12-13 (no more scheduler deadlock), but the generated
  cache-bank model returns a garbage fill address (`MEM_REQ addr=0x146044e`)
  and the core receives `instr=00000000` for every fetch.  `RAM_DUMP` shows the
  kernel image is at `0x80000000` (first word `0x00005197`), while the fetch
  request is for `0x20000000`-based lines.  The defect is in the generated
  `addr_stc` struct slice of `VX_cache_bank`, not in the workload.  Patching
  `addr_stc = core_req_addr` and directly connecting the single bank still
  leaves `instr=00000000` and `MEM_REQ addr=0x146044e`, so another generated
  slice (tag/data line index or mreq queue data-out) is also corrupt.  A final
  proxy attempt added a dedicated fetch port on the unused top memory bank 0,
  reading the kernel line directly from the testbench RAM; the model built,
  and the FDBG monitor shows `st=1 req=1 bank=0 pc=20000000 addr=1000000`,
  while the testbench `MEM_RD` is still at byte `0x0` with response tag `0`.
  The top memory adapter captured the earlier pre-CTA PC0 request (addr/tag 0)
  and the fetch adapter waits for a `0x3FF`-tagged response, so it is stuck.
  The generated ICache bypass path is also unusable: it returns an immediate
  zero response without a top-level memory request.  Partial logs are
  preserved; this is not PASS.  Gate-level Nano is tied to the same HOLD.

The 16 GB WSL memory cap was raised to 24 GB
(`C:\Users\gg060\.wslconfig`) during sign-off; the CPU boundary-finish job was
interrupted by the required WSL restart and relaunched afterwards.

q0-shift, q1-LR, q2-UL and q3-UR are passing route databases (DRC 0,
antenna 0, macro/PDN audit pass).  q2's persistent met1 short was root-caused
to the antenna repair's incremental global route: it rewrote `net17509`'s
guides and inserted a met2 jumper straight through the dp macro OBS; the
pre-antenna GRT guides do not touch the macro.  Re-running the fresh detailed
route on the original `5_1_grt` (30 diodes and 110 legal guides intact) gives
**DRC 0** and a real `net17509` wire; four **diode-only** antenna rounds then
reduce the antenna nets 410 -> 65 -> 11 -> 3 -> 0 with DRC 0.  q2 completion
`work/runs/q2-recovery/completion.json` is
`PLATFORM_PHYSICAL_ROUTE_STAGE_PASS` with 17 macros and 1524/1524 signal pins
reached, VDD/VSS PASS.  The outward-only dp LEF variant was rejected earlier
(43 DRC).

The partition top was assembled from the four block completions
(`work/top-config`, 7400 um die, 2366 chip pins).  Its CTS first failed because
CTS inserted a clock buffer at the q0 block clock pin inside the block bbox;
the CTS database was recovered by moving the buffer to the 109.48 um channel
and legalizing (100% DPL success).  The top global route was forced to
met1-met5 (the block met5 OBS is removed in the top views), but the top
`5_2_route` still reported about 106k violations: the four blocks expose
15,868 port bits at their boundaries while the partition top has only ~1k
top-level cells, so the block-pin rows were unbuffered.  Inserting one
`sky130_fd_sc_hd__buf_2` per simple block port bit (13,498 pin-access buffers
generated by `scripts/buffer_top_ports.py`) makes the top `5_2_route`
**DRC 0 and antenna 0**; `5_route.odb` and `6_final.{v,def,sdc,odb}` are
written and the top SPEF is extracted (15,875 nets).  The top completion is
`work/runs/43082aff.../completion.json`
(`PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`, 4 block macros, VDD/VSS PASS) and its
abstract LEF/LIB are generated.  The intermediate full-chip STA on the
pre-ECO views reported setup -2.466 ns / hold -0.713 ns; the final ECO views
(met5 top clocks, q0 clock skew + bus upsizing, q2 bus upsizing + repeater)
close it at **setup +0.048 ns / TNS 0** and **hold +0.022 ns / TNS 0**.
The original hold -5.213 ns was mostly a constraint bug: ORFS wrote
`6_final.sdc` without the `set_clock_latency 4.5` on the virtual `io_clock`
that the source `constraint.sdc` defines.  Restoring the latency in
`work/runs/top-fullchip-sta-fixed.sdc` removes 4.5 ns of fake hold skew; the
remaining timing gap was closed by the clock/bus ECOs.  The 30-workload
power re-measurement is complete: 30/30 packaged SAIFs, top + q0..q3,
average **1179.81 mW** versus **1263.79 mW** baseline over the 27 workloads
whose packaged baseline top power exists (-6.64%); the other three baseline
tops (`p1-seed03`, `p2-seed08`, `p3-seed09`) are missing from the package.
Annotation coverage is 99.97% at the top and 88.2/95.9/90.4/97.0% for
q0/q1/q2/q3; the unannotated pins are almost all `ANTENNA_*` diodes and the
renamed CTS buffers.  Records are in `work/power-30/records.json`, completion
in `work/power-30/completion.json`.

### Gate-replay residual blocker (2026-12-13)

The mapped-replay proxy (`physical-project.v`) is a generated RTL expansion, not
the final gate netlist.  Its `VX_cache_bank` `addr_stc` struct slice returns
`0x146044e` instead of the requested line `0x2000000`; the proxy's cache-bypass
path also returns an immediate zero response without a top-level memory
request.  The actual final netlist is
`work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-top-eco/6_final.v`
plus the four block `6_final.v` views, with the standard-cell models at
`/home/qunqing/.ciel/ciel/sky130/versions/.../sky130A/libs.ref/sky130_fd_sc_hd/verilog/`.
Those netlists were not simulated yet (about 274 MB and >1.4M cells in q0), so
the gate replay remains **HOLD**; no PASS is claimed without the
`STUDENT_GPU_COMPLETE` marker and bit comparison.

A second, smaller route was set up from the Yosys mapped netlists:
`work/gate-netlist/1_2_yosys.fixed.v` (13,498 top buffer pin fixes: LEF `.Y`
renamed to the sky130 functional-model `.X`, while `inv_4` etc. keep `.Y`) plus
`work/blocks/{q0_LL,q1_LR,q2_UL,q3_UR}/block.v`, the sky130 cell models, the
OpenRAM macro models, and a netlist-aware bridge issuing `CMD_START`.  Verilator
`--lint-only` elaborated the full hierarchy and reached q3 with only warnings,
but the process was terminated by the environment (`%Error: Verilator threw
signal 15`, `rc=143`) before completion.  A detached `tmux` retry was also
stopped when the WSL VM went idle (the log stops at a warning with no `rc=` and
no `%Error`, and the session/process are gone).  No full netlist `librtlsim.so`
was produced and no netlist run completed, so this route is also **HOLD**.  The
lint logs are `work/gate-netlist/lint-1h.log` and
`work/gate-netlist/lint.log`.

## Timing findings

The regenerated macros are slightly smaller/larger than the frozen baseline
sizes.  Because the partition macro placement is by lower-left corner, the
SRAM clock/top pins were several um from the baseline positions.  Shifting the
macros so their top-right corners match the baseline reduced the q0 macro-read
r2r WNS from -1.49 ns to -0.67 ns at GRT; after routing and one ECO pass q0
still has r2r -1.166 ns overall -1.874 ns.  The q0 worst path is the
falling-edge dcache SRAM `dout1` through a long buffer/mux chain into
`core_rsp_queue`.  The macro's own clk-to-Q is only 0.28-0.43 ns in the
regenerated LIB; the delay is the **~2.5 mm bus** from the dcache data-slice
read mux to the queue capture flops, which GPL parked next to their output
loads with 7 repeater stages.  The standard post-route ECO marks the macro
net `dont_touch`, so it cannot repair this bus.  The q0 pull variants did not
close it: `gpu_block_pull_flops.tcl` moved only 23/152 queue flops (the
critical `buffer_r[39]` stayed at x~2.55 mm) and the q0-pull repair WNS was
-2.091 ns; the direct pull moved 152/152 flops but made the queue-internal
`buffer_r -> data_out_r` path the new worst (q0-timing direct repair WNS
-1.637 ns), worse than the q0-timing base GRT r2r of -0.568 ns.  The q0-shift
route remains the passing physical route with r2r -1.166 ns.  An aggressive useful-skew
pass on the old placement closed several paths (e.g. -0.957 -> -0.430,
-0.544 -> -0.017, -0.494 -> +0.073) but the worst group stalled near -0.61 ns
because its 0.051 ns hold margin permits only the smallest clock delay.  q1's
second ECO pass reached r2r -0.0227 ns with overall -0.242 ns and hold
+0.112 ns.  q2 and q3 internal r2r paths report positive slack; their overall
negative block WNS values are I/O boundary paths.  q0 remains the block-level
timing risk.

The timing-driven q0 placement was also routed to completion (DRC 0,
antenna 0), but its post-route r2r is **-2.983 ns** (worst path
`dcache data_slice[6] -> core_rsp_queue.data_out_r[25]`), i.e. worse than the
-0.977 ns worst-path / -1.166 ns overall of q0-shift.  The base-GRT
-0.568 ns of that variant did not survive routing/fill, so it is not a
candidate for the timing sign-off.

The full-chip STA has now run on the assembled final views.  The corrected
constraints were the starting point (setup -2.466 / hold -0.713); the final
ECO sequence closes timing at **setup +0.048 ns / TNS 0** and **hold
+0.022 ns / TNS 0**.  The decisive changes were routing the top q0 clock net
on met5 and the shared q1/q2/q3 clock net on track-aligned met5, removing the
q0 SRAM clock delay chain in two steps, upsizing the q0 dcache read bus, and
upsizing the q2 icache bus plus one mid-net repeater.  All ECO databases are
DRC 0 / antenna 0 and pass the block macro/PDN audits.

## Functional / protocol / Nano

- Gate-level replay of the new netlist: **HOLD**.  The Vortex 3.0 source and
  v3.0.1 toolchain were rebuilt, the actual 37 `VX_*_ram_asic` instances were
  bound to the four regenerated OpenRAM macros (`project-banked.v`), and the
  reconstructed functional rtlsim reproduces all 1000 packaged GPU functional
  records exactly (status and bits).  The **mapped** netlist replay has not
  reached the workload marker yet.  The build's own `case-0.log` and three
  later runs show `[VXDRV] Warning: CP has not retired a command in 10s`,
  `Q_SEQNUM=28 target=29`, `CP_CTRL=0x1`, `CP_STATUS=0x1`, `Q_ERROR=0x0`; that
  warning is a **host wall-clock** 10 s poll warning, not a simulation-time
  stall, and the gate model continues to advance.  The build's
  `completion.json` is `HOLD` after a 2400 s wrapper timeout with
  `records: []`.  Runs reached 831.6M / 826.9M / 826.9M ps, then
  1.77B / 1.84B / 1.80B ps, and the final no-wrapper run reached
  **6.31B / 6.31B / 6.36B ps after 9 h 22 min** with no completion marker.
  That is far beyond the RTL reference workload (~1.0-1.5 ms simulated).
  Additional instrumentation (`work/gate-case-0-monitor.log`,
  `work/gate-case-0-dram-write.log`) shows the hardware core
  `busy=1` while the top-level memory port issues **no request**
  (`req0=0, req1=0`) for 13M consecutive ticks; the software command
  processor does read the host ring (`DRAM_READ ... host=1`) and writes its
  completion slot (`DRAM_WRITE ... host=1`).  A CTA-dispatcher monitor adds
  the decisive result: `CTA_DISP busy=1 fire=1 PC=20000000 param=00013000
  init=1` — the kernel **does launch** with the correct device PC — but the
  fetch/cache path still issues no top-level memory request.  Substituting
  the OpenRAM macros with the frozen behavioral `VX_sp_ram_asic`/
  `VX_dp_ram_asic` models (`functional-sram-derivation.json`) and driving
  the core start pin directly (`direct-start-derivation.json`) did not change
  this.  The blocker is therefore in the mapped netlist's post-launch fetch/
  cache path, not in the host queue, the start path or the SRAM model.
  **Update (2026-12-13, fetch/data bypasses):** the fetch path now executes
  the kernel.  The bypass line address was corrected to `f_pc[29:4]`, the
  pre-CTA PC0 request was suppressed, top bank 0 was dedicated to fetch and
  the unused generated ICache request was tied off; `FVALID` shows the real
  instruction stream (`00005197 80018193 ...`).  The data path was replaced
  by an uncached line-backed adapter on the DCache coalescer's 2x64-bit word
  interface, with the bank-adapter map `byte = (addr * NUM_BANKS + bank) *
  64`; stack stores/loads now reach the intended line offsets.  The remaining
  failure is SIMT thread-mask control: `memcpy` returns with tmask `0x1`, the
  `__init_tls` epilogue `lw ra,12(sp)` writes only lane 0 (data `80000034`),
  then `memset`'s trailing reconvergence sets tmask `0xF` and the `ret` uses
  lane 3's uninitialized `x1 = 0xbaadf00d`, running the PC to
  `0x2eab.../0x38cb...`.  This is a generated `vx_tmc`/`vx_join`/per-lane
  operand-path defect, not a memory-map defect, so the gate replay remains
  HOLD.  The host is additionally memory-starved by an unrelated CPU
  OpenROAD `detail_route` job (about 23 GB of 27 GB); proxy rebuilds with
  Verilator's default `-j16` were killed with `signal 15`, so rebuilds must
  pass `THREADS=2` and wait for that job.  The real-netlist Verilator retry
  (with `-O0 --no-timing -fno-inline`) then ran for 9 h 50 min at the 27 GB
  memory limit (swap 9 GB) with no `obj_dir` or `librtlsim.so`; at the user's
  request it was stopped on 2026-12-14 11:20.  The gate replay therefore
  remains HOLD and no PASS is claimed.  The final partial logs are
  `work/gate-case-{0,330,660}-partial-6.3B.log`; earlier partials are
  `work/gate-case-*-partial-831M.log` and
  `work/gate-case-*-partial-1.8B.log`.  Gate-level replay and gate-level
  Nano remain **HOLD**: the functional RTL replay is PASS (1000/1000), but
  the mapped gate replay is not.
- Protocol MINI-31/32/33: **PASS**.  The reconstructed driver executes the
  frozen protocol parameters on the actual GPU RTL at `vortex_physical_top`
  ports.  Each of the 90 case/seed records ran in all three counter classes
  (0/4/7); outputs are identical across classes and bit-exact against the
  frozen golden.  MINI-31 applied seeded stalls on both memory request and
  response handshakes with zero stability violations; MINI-32 held every host
  response for the declared number of cycles; MINI-33 injected reset while the
  device was busy, replayed every DCR write, and the reissued launch completed
  bit-exact.  Evidence:
  `inputs/sources/build/student-mini/gpu-protocol-results/c9c5fbcc4845d6f193a94d6037fd1c9bcec77d7101ab8ca141aa169d7bceae09/completion.json`
  (`GPU_PROTOCOL_QUALIFICATION_PASS`, failures `[]`, 90/90 PASS).  The baseline
  device-launch counts came from a separate `gpu-platform-rtl` build and shard
  run of the same 90 ordinals
  (`build/student-mini/gpu-platform-rtl/bab05b8d...`).
- GPU Nano (SimX): **PASS**.  The
  packaged candidate omitted `qat.pt`, `qat.npz` and the whole
  `native-quality` audit directory.  The surviving `fp32.pt` and `ptq.npz`
  are byte-identical to the frozen candidate lineage, so the QAT child was
  rebuilt from that exact FP32 checkpoint with the frozen recipe
  (`scripts/reconstruct_student_mini_nano_qat.py`: seed 1, AdamW 5e-4,
  500 steps, batch 16, validation-only checkpoint choice).  The independent
  audit now passes: `REFERENCE_QUALITY_STAGE_PASS`, selection `ptq_exact`
  (validation 8/8 vs QAT 7/8), regression 12/12 for fp32/PTQ/QAT
  (`inputs/sources/build/student-mini/native-quality/46399a1f.../audit.json`,
  `.../validation-selection.json`).  All 12 frozen questions were then
  executed on the SimX GPU target and joined to the selected PTQ model:
  every session is `NUMERICAL_SESSION_STAGE_PASS` with the expected token
  stream and full BF16 state/logit match; the batch summary is
  `work/nano-gpu-summary.json` (`GPU_NANO_SESSIONS_PASS`, 12/12, failures
  `[]`).  Gate-level Nano remains HOLD only until the mapped gate replay
  completes.

These HOLDs are reported rather than replaced with baseline evidence.

## Current tool notes

- OpenROAD 26Q2 lacks `set_extraction_rules_file`; `6_report` and
  `post_route_timing.tcl` use the 26Q2 `extract_parasitics -ext_model_file`
  form.  This is recorded in the scripts.
- The q2 dp macro needs an outward pin-access dogbone: an inward dogbone
  shorts against the macro's full-interior met4 OBS.  The outward LEF/GDS is
  `work/macros/outward/vortex_dp_80x64_w4.{lef,gds}`.
- The q2 dp met2 OBS also attracted antenna-diode jumpers in detailed
  routing.  The accepted q2 flow therefore skips the GRT `repair_antennas`
  jumpers entirely and uses repeated `repair_antennas -diode_only` rounds
  after a clean fresh DRT; the final route has DRC 0 and antenna 0.
- The top-level CTS/DPL hooks (`gpu_top_skip_empty_metrics.tcl`) move any
  non-block cell found inside a hardened block bbox into the free channel
  before detailed placement; this recovered both the `3_5_place_dp` and CTS
  `wire1086` failures.  The top route and the final ECO views are PASS;
  full-chip timing is PASS at setup +0.048 ns / hold +0.022 ns.


## GPU software optimization candidate (2026-12-15)

Source-only candidate `GPU-P3-A1-fast-rne-route-zero` is in
`candidate/gpu-p3/` (`student_mini.cu`, `platform_full.cu`,
`student_mini_native_nano.c`).  It enables exact fast RNE primitives
(`COURSE_PROMOTION_GPU_FAST_RNE=1`, split into FAST_SCALE/FAST_Q22) and the
P3 `route == 0.0f` 16-word zero early exit (`COURSE_PROMOTION_P3_ROUTE_ZERO=1`).
The candidate is device software only; final physical views, DEF, SPEF, SDC and
netlist are unchanged, so the physical route/DRC/antenna and full-chip STA
sign-off above remain the applicable hardware sign-off (no new hardware ECO).
Candidate device fatbin SHA-256: `6340f02944c7a7a06e0b9fe48cafbd42cceddca27a6d5babef2ea3d6757b9d5b`.

Correctness/performance measured in this isolated tree:
- Host functional verifier 1000/1000 exact (supporting only).
- Candidate RTL board: 1000/1000 exact vs frozen golden (5 transient `exit -11`
  simulator process failures at ordinals 19, 276, 453, 613, 736 were rerun and
  passed; no missing records).
- Baseline local rebuilt RTL board: 1000/1000 exact (4 transient `exit -11`
  failures at ordinals 123, 410, 476, 742 were rerun and passed;
  `work/optimization/board_baseline`, `summary_full/`).
- Nano SimX 12/12 exact tokens/full BF16 state; geometric-mean cycles +39.48%.
- Nano RTL full 12 frozen questions: **12/12 exact** tokens/state, geometric
  cycle speedup 1.396825x (+39.68%), total 132,751,799 -> 95,244,669 cycles.
  Nano q00 timing split with identical mcycle instrumentation: full-session
  6,671,159 -> 4,754,659 cycles (1.4031x, +40.31%), first-token 3,652,275 ->
  2,423,879 (1.5068x, +50.68%), mean inter-token 970,739 -> 741,614
  (1.3090x, +30.90%).  Evidence:
  `work/optimization/nano_rtl_summary.json`, `nano_rtl_q00_summary.json`,
  `nano_rtl_{baseline,candidate}/`.

Optimization result (matched local RTL, 1000 records, all exact):
all-operator geometric-mean cycle speedup **1.25741x (+25.74%)** (P1 1.02513x
/+2.51%, P2 1.04694x/+4.69%, P3 1.86269x/+86.27%; valid-OK only 1.34400x
/+34.40%); total cycles 164,373,973 -> 113,215,110 (1.45187x); no record
regressed >5% (max slowdown +0.661%, 20 scale-max records; P3 all faster).
Ablation over matched 52-record subset (all 52 exact per variant): scale_only
+17.73% all/+37.79% P3, q22_only +9.36%/+22.21%, route_only +4.75%/+11.07%,
runtime_inline +0.15%/+0.29% (rejected); final candidate +38.60%/+100.22% on
that stratified subset.  Evidence: `work/optimization/summary_full/`,
`work/optimization/ablation_summary/`, `GPU_REPORT.md`.

Post-route gate-level replay and candidate block power (2026-12-15 update):
- Root causes found and documented in `work/optimization/GATE_REPLAY_ROOT_CAUSE.md`:
  this top-netlist defect qualifies the earlier top-level "final ECO views
  PASS" statement for top-port completeness/full-top gate simulation/top power;
  the q0..q3 routed block views, DRC/antenna results and recorded STA path
  margins remain as reported.  (1) top physical netlist lost all 13,498
  `top_port_buf` cells because `scripts/buffer_top_ports.py:89` used `.Y`
  instead of Liberty pin `.X`; synthesis log has
  the 1000-message-capped `STA-0201 ... port Y not found` warnings and removed
  13,499 instances / 6,687 nets; final top has 0 `top_port_buf`/0 `buf_2`, while
  corrected logical top has 13,498 `.X` buffers and the fixed gatesim program has
  0 undriven nets (broken final top program: 6,773 undriven nets).
  (2) physical q2 icache has the latency-3 `PIPE_EX=1` stage
  (`bank.g_bubble_occ.commit_valid`=7, `bank.g_fill_inflight.fill_busy`=5;
  q0/q1/q3=0; pre-route q2 already 7/5) while official `project-banked.v` has
  `_param_ABA75_LATENCY=2`; rebuilt copy
  `work/optimization/gpu-macro-boundary-lat3/project-banked.v` changes only that
  one byte.
- Rebuilt latency-3 activity RTL baseline outputs/cycles match frozen golden
  exactly on ordinals 0/330/660/710 (cycles 104,582 / 112,569 / 211,720 /
  368,795); baseline window durations match packaged power-30 p1/p2/p3-seed01
  SAIF durations (108,003 / 115,990 / 215,091 cycles).
- 8/8 baseline+candidate gate replays on fixed logical top + final routed
  q0..q3 blocks are exact (0 mismatched cycles, 0 races): base/cand checked
  cycles 108,003/106,066, 115,990/114,074, 215,091/109,928, 372,166/33,370;
  candidate outputs exact on all 4.  In addition, all 30 candidate gate
  replays on the 30 packaged power workloads are exact (0 mismatches, 0 races,
  outputs match golden).
- Candidate q0..q3 block power measured with extracted gatesim SAIF at 100.0%
  pin annotation (0 unannotated) on final routed ODB/SDC/SPEF.  For the 30
  packaged power workloads: total block energy 51.819608 -> 38.962494 mJ
  (-24.811%), equal-weight mean per-workload energy delta -17.483% (range
  -48.956% to -1.694%), mean block power 1178.764 -> 1178.696 mW (-0.006%,
  per-workload range -0.053% to +0.086%).  Extra 4-workload set including the
  P3 route-zero stress ordinal 710: total block energy 9.558912 -> 4.282979 mJ
  (-55.194%), mean block power 1178.312 -> 1178.064 mW (-0.021%), energy
  deltas -1.798% / -1.662% / -48.839% / -91.049%.  Baseline gate replay
  matches packaged `work/power-30` block sums within 0.043% on the three
  matching seed-01 workloads.  Cross-check: earlier local latency-2 boards
  differed from packaged cycles by the latency mismatch, not OpenRAM; rebuilt
  latency-3 reproduces packaged cycles exactly.

Remaining HOLDs after optimization: full 1000-record x2 post-route netlist
replay, official latency-2 boundary vs physical latency-3 q2 equivalence,
top-level physical power/full-top gate simulation (missing top_port_buf cells;
top physical rebuild required), and gate-level Nano replay.  Evidence:
`work/optimization/gate_power_evidence.json`,
`work/optimization/candidate_power_30/summary.json`,
`GATE_REPLAY_ROOT_CAUSE.md`, `work/optimization/evidence.json`; report:
`GPU_REPORT.md`.
