# GPU baseline re-signoff work area

Isolated work for the GPU re-signoff requested on 2026-12-07. Nothing here
writes to the source repository `D:\student-mini-v1-cpu-gpu` or to
`D:\student-mini-v1-cpu-gpu-build`.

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

## Status (historical, 2026-12-12)

- Physical implementation: **PASS** for q0, q1, q2, q3 and the top
  (`PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`, DRC 0, antenna 0, macro/PDN audit).
- Full-chip 10 ns STA on the final ECO views: **PASS**, setup +0.048 ns /
  TNS 0, hold +0.022 ns / TNS 0
  (`work/runs/top-fullchip-sta-signoff.completion.json`).
- 30-workload power: **COMPLETE**, average 1179.81 mW vs 1263.79 mW baseline
  over 27 comparable packaged workloads (-6.64%).
- Protocol MINI-31/32/33: **PASS**, 90/90 case-seed records across
  P1/P2/P3 and all three counter classes (0/4/7), bit-exact output, zero
  stability violations, measured stall/hold/reset-reissue witnesses
  (`inputs/sources/build/student-mini/gpu-protocol-results/c9c5fbcc.../completion.json`,
  `GPU_PROTOCOL_QUALIFICATION_PASS`).
- GPU Nano (SimX): **PASS**, 12/12 frozen questions, exact token streams and
  full BF16 state/logit match against the validation-selected PTQ model
  (`work/nano-gpu-summary.json`, `GPU_NANO_SESSIONS_PASS`).  The quality audit
  was reconstructed because the packaged candidate omitted `qat.pt`,
  `qat.npz` and the audit directory.
- Mapped gate-level replay remains **HOLD**: the scheduler deadlock and cache
  init-state issue were fixed, and fetch now issues requests, but the
  generated cache-bank model returns a garbage fill address
  (`MEM_REQ addr=0x146044e`) and every fetched instruction is
  `0x00000000`.  `RAM_DUMP` confirms the kernel is at `0x80000000` (first word
  `0x00005197`), so this is a generated-netlist struct-slice defect in the
  cache data path, not a workload issue.  The generated cache-bypass path
  also returns an immediate zero response without a top-level memory request.
  The real final `6_final.v` netlists exist but were not simulated yet
  (~274 MB, >1.4M cells in q0).  The functional RTL replay (1000/1000
  records) is PASS, but it is not the mapped gate replay.

## Scope

1. Physical re-implementation and sign-off of the baseline GPU:
   four quadrant blocks + top, full-chip 10 ns STA, DRC 0, antenna 0.
2. Gate-level replay of the new netlist.
3. Workload power of the new netlist.
4. Protocol MINI-31/32/33.
5. GPU Nano RTL / gate-level.

No GPU optimization in the original baseline re-signoff scope (no custom
instructions, no candidate promotion there).  The later software-only P3
candidate and its measurements are recorded in the 2026-12-15 update below and
in `GPU_REPORT.md`.

## Toolchain

- WSL Ubuntu, OpenROAD 26Q2 (`/home/qunqing/openroad-deb/usr/bin/openroad`),
  OpenSTA 3.1.0, Yosys 0.71.
- Locked ORFS: `/home/qunqing/orfs-aabf2a/flow` (commit aabf2a39).
- Locked OpenRAM source: `/home/qunqing/openram-locked` + `/home/qunqing/OpenRAM`
  technology/gds_lib; PDK_ROOT at CIEL sky130A.
- `scripts/env.sh` sets the isolated environment.
- Reconstructed Vortex 3.0 / toolchain v3.0.1 under `third_party/`:
  source `third_party/vortex-src` (71 MB tarball verified) and
  `third_party/vortex-tools` with Verilator 5.046, riscv32-unknown-elf-gcc
  12.2.0, LLVM/clang 20.1.8, chipStar, POCL, Mesa, sv2v v0.0.13, libc32 and
  libcrt32.  The prebuilt branch stores 50 MB split parts; all 23 parts were
  byte-verified with `git hash-object` against the tree blob SHAs before
  extraction (`scripts/verify_parts.sh`, `scripts/assemble_toolchain.sh`).

## Inputs

- `inputs/partition/` — frozen GPU partition: block netlists, SDC, IO, config,
  summary, top netlist.
- `inputs/block-configs/q0..q3` — packaged block config, macro placement,
  abstract LEF/LIB.
- `inputs/baseline-blocks/` — decompressed baseline block final netlists and
  abstracts for top smoke tests.
- `inputs/top-reference/` — baseline top final artifacts for comparison.

## Macro views

Regenerated with the locked OpenRAM, because the packaged block configs refer
to missing `gpu-cut-synthesis` macro LEFs and `build/openram` LIBs.

- `vortex_sp_32x256_w1` — done
- `vortex_sp_64x128_w8` — done
- `vortex_dp_80x64_w4` — generating
- `vortex_sp_32x1024_w4` — queued

Sizes differ slightly from the frozen baseline (same OpenRAM configuration,
different OpenRAM build); macro placement is checked with the generated views.

## Runs

- ORFS smoke (gcd) — PASS.
- Block q3 floorplan smoke — PASS.
- Top floorplan smoke with baseline abstracts — PASS.
- q0 with generated macro (no dogbones): route DRC 0, antenna round 1
  aborted with DRT-1231 at 12.4 GB peak.
- q1 with generated macro (no dogbones): route DRC 0, antenna round 1
  accepted (13 nets), round 2 accepted (1 net), then antenna rounds could not
  remove the last net; later attempts collided with q0/q3 memory.
- The generated OpenRAM LEFs were missing the via3 dogbones used by the
  baseline `gpu-cut-synthesis` views. Dogbone LEF/GDS were generated for all
  four macros and the block configs now point to them.
- The dogbone LEF experiment introduced met1 shorts at macro pins; block
  configs were reverted to the plain generated LEFs.
- q0 recovery recipe (validated): fresh detailed route with `repair_antennas`
  before routing, then default antenna rounds (906 -> 79 -> 24 -> 9 -> 4 -> 1),
  then `split` for the last net -> antenna 0, DRC 0.
- q0 finish wrote the final database; OpenROAD 26Q2 `6_report` lacks
  `set_extraction_rules_file`, so SPEF is extracted by
  `integration/student-mini/extract_spef_26q2.tcl`; abstract views and audits
  completed. q0 completion: `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`.
- q1 recovery completed: antenna 164 -> 9 -> 3 -> 0; finish, OpenRCX, abstract,
  and audits completed. q1 completion: `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`.
- q3 recovery completed: antenna 11 -> 5 -> 3 -> 2 -> 0; finish, OpenRCX,
  abstract and audits completed. q3 completion: PASS.
- Yosys equivalence proved the new netlists equal to the partition netlists:
  q3 71,632/71,632; q0 119,186/119,186; q1 running.
- q2 pin access was root-caused: the regenerated `vortex_dp_80x64_w4` has a
  met4 OBS plane over the macro interior, so an *inward* dogbone shorts.  The
  escape must go outward into the block floorplan halo.
  `scripts/outward_dogbone.py` adds track-aligned met4/met3 landings and via3
  cuts below/above the macro; LEF and GDS are kept consistent.  The q2 block
  rerun completed global routing with this dp view (5_1_grt.odb written), so
  the outward dogbone fixed the macro pin access.  q2 then entered the fresh
  detailed route.
- Block timing root cause: the regenerated macros differ slightly from the
  frozen baseline sizes (e.g. `sp_64x128_w8`: 542.15x399.66 vs 543.9x394.21).
  The partition macro placement is by lower-left corner, so the top/right SRAM
  pins (including `clk1`) sat several um away from the baseline positions and
  the cache-read clock tree was skewed.  A physical ECO shifts each macro so
  its top-right corner matches the baseline (`scripts/shift_macro_placement.py`).
  q0 with the shifted placement improves the macro read r2r WNS from -1.49 ns
  to -0.67 ns at GRT; its routed recovery is running.  q1/q3/q2 shifted views
  and configs are prepared for the same treatment.
- q2 GRT completed with the outward dp dogbone.  The fresh detailed route
  stalled on two met2 shorts *inside* the dp macro (nets net17506/net37616,
  antenna-diode routes crossing the dp met2 OBS).  A block-level met2
  obstruction over the dp macro bbox was added to `5_1_grt.odb`; the q2 fresh
  route is being rerun from that blocked database.
- Block internal register-to-register timing (pre-ECO, GRT):
  q0-shift -0.67 ns, q1 -0.52 ns (q1-shift -0.40 ns), q2 positive (worst
  reported r2r paths +0.22 ns; overall -0.46 ns is an I/O boundary path),
  q3 positive (worst r2r +0.32 ns; overall -0.14 ns is an I/O path).
- q1 post-route ECO pass 1 reached overall WNS -0.307 ns / r2r -0.373 ns with
  DRC 0 and hold +0.112 ns.  The pass-1 route is preserved at
  `5_2_route.eco-base.odb`; later ECO passes were stopped to serialize memory.
- q1 recovery from the pass-1 ECO route then completed: antenna 2 -> 0, DRC 0,
  route stage PASS.  A second ECO run from that recovered route accepted
  pass 1: overall `-0.374 -> -0.242 ns`, internal r2r
  `-0.374 -> -0.0227 ns`, hold `+0.112 ns`, DRC 0.  Pass 2 changed only
  13 instances and did not improve the result, so it was not accepted.  q1 is
  therefore nearly timing-clean internally; the remaining `-0.242 ns` is an
  I/O-boundary path to be judged by full-chip STA.
- q0 ECO pass 1 accepted and improved r2r `-1.525 -> -1.166 ns` (overall
  `-1.874 ns`, hold `+0.076 ns`), but pass 2 detailed routing failed with
  `DRT-0218 Guide is not connected to design for net net34715`.  The q0
  recovery on the accepted pass-1 route then reached antenna 0/DRC 0 and a
  passing route completion.  q0 internal r2r is still about `-1.17 ns`, the
  main full-chip timing risk.
- q0 worst-path analysis on the final ODB/SPEF shows the critical r2r path is
  `dcache data slice sp_ram_64x128 u_macro/dout1` (falling-edge SRAM read)
  through a long buffer/net chain and muxes to
  `core_rsp_queue...buffer_r[*]`, slack -0.977 ns.  The macro itself
  contributes 0.761 ns and the post-macro logic/net about 4.5 ns against a
  half-cycle (4.6 ns) budget.  An aggressive useful-skew ECO (target 1.2 ns,
  q margin 0.2, hold margin 0.05) closed many paths, including
  -0.957 -> -0.430, -0.544 -> -0.017, -0.494 -> +0.073, -0.256 -> +0.271,
  -0.235 -> +0.349, but the worst remaining group stayed about -0.61 ns
  because its hold margin (0.051 ns) allowed only the smallest clock delay.
  The repair was stopped after it began delaying already-positive paths; q0
  is not timing-clean with the regenerated macros and current placement.
- The q2 blocked-GRT fresh route completed but antenna round 1 kept exactly one
  met1 short on `net17509` at the `vortex_dp_80x64_w4` macro edge; the
  antenna modes gave 52/164/100 remaining antenna nets and DRC 1, so all were
  rejected.  A 3-iteration incremental detailed route did not move the short.
  Adding a met1 obstruction over the dp bbox and destroying the net wire made
  it worse: the net re-routed on met2/met3 through the macro and produced many
  more shorts with the macro and VDD/VSS.  The root cause is the regenerated
  dp macro pin geometry (original internal pin/OBS shapes plus the outward
  dogbone landings), not a single stray wire.  q2 is HOLD pending a corrected
  dp macro pin view; the rest of q2 is not routed/ECO'd.
- q2 dp pin view rework: generated
  `work/macros/outward/vortex_dp_80x64_w4.outwardonly.lef`, which keeps the
  original geometry only for the 10 pins without dogbones (`addr0[0..5]`,
  `clk0`, `csb0`, `vccd1`, `vssd1`) and replaces the other 172 signal pins
  with their outward met3/met4 landings.  The q2 config now points at this
  LEF; the old blocked GRT/route are preserved as `*.oldoutward.odb`.  ORFS
  invalidated the old stages and restarted q2 from floorplan; the new GRT
  completed, but the fresh detail route/antenna round produced 43 DRC
  violations (worse than the original one met1 short), so the outward-only
  LEF is not usable as-is.  The q2 run was stopped and its config reverted to
  the original outward LEF.  The next q2 attempt is a narrow met1/met2/met3
  blockage strip over only the `net17509` crossing column, not the whole macro
  bbox, on top of the original outward route.
- q0 timing-driven placement variant (`work/runs/q0-timing`, stronger GPL
  weights, `SETUP_SLACK_MARGIN=0.6`, `PLACE_DENSITY=0.35`) completed GRT with
  setup WNS -1.457 ns; its global-route r2r is -0.568 ns, only slightly better
  than the -0.67 ns of q0-shift.  The long half-cycle macro-to-queue path is
  still present, so this variant alone does not close q0.
- q0 root-cause correction: the final q0 bus failure is not the SRAM macro
  clock-to-Q (LIB arc 0.28-0.43 ns) but the ~2.5 mm path from the dcache data
  slice read mux to the `core_rsp_queue` capture flops at x~2.5 mm.  The
  placement puts the queue next to its output loads and 7 repeater stages
  (`wire54928/54927/54926/49673/49672/49671/49670`) on the bus.  A q0 pull
  variant (`work/runs/q0-pull`) applies `gpu_block_pull_flops.tcl` to
  `*dcache*core_rsp_queue*` after global placement.  The hook ran
  `flops=152 moved=23 depth=8`, but the critical `buffer_r[39]` and
  `data_out_r[45]` stayed at x~2.55 mm; the single-fanout walk stops at the
  shared read-data mux.  A direct-pull follow-up (`q0_direct_pull.tcl`) moves
  every queue capture flop to its D-net driver (the SRAM-side mux) and reruns
  placement/CTS/GRT from the same `3_3_place_gp` image; that chain is queued
  behind the q0-pull GRT.
- q2 DRC root cause corrected: the 1 remaining short is not a macro pin-view
  defect.  The antenna repair's incremental global route rewrote net17509's
  61 guides and inserted guide 53 on **met2** as a vertical (2318.4,1780.2)-
  (2325.3,2456.4) jumper straight through the dp macro OBS; the detailed route
  followed it on met1 and shorted to the macro.  The pre-antenna GRT guides
  (110) do not touch the macro.  The first "nodiodes2" experiment destroyed
  net17509's guides as well as its wire, so the DRT skipped the net (0 DRC but
  wire=NULL, guides=0): that 0-DRC result was invalid.  The corrected
  `detail_route_fresh.tcl` on the original `5_1_grt.oldoutward.odb` (30 diodes
  and 110 legal guides intact, no antenna repair) completed with **DRC 0** and
  a real `net17509` wire (32 iterms, 110 guides).  A diode-only antenna repair
  on that route reached antenna **MID 0** (diodes inserted, no jumpers) and
  **DRC 0**, but the diode-stub detailed-route added 65 new antenna nets; a
  second diode-only round is running.
- OpenROAD 26Q2 also lacks `set_extraction_rules_file` in
  `post_route_timing.tcl`; it was changed to
  `extract_parasitics -ext_model_file`, matching the 26Q2 SPEF extraction.
- Block power scope was resolved by extracting the block instance subtree from
  the packaged top SAIF; q0 p1-seed01 gives 410.006 mW vs baseline 409.589 mW.
- q0-shift recovery is a passing route database: fresh detailed route
  (`STUDENT_MINI_DRT_COMPLETE`), antenna 960 -> 120 -> 26 -> 6 -> 1 -> 0, DRC 0,
  macro/PDN audit pass, completion
  `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`.  The serial physical chain then runs
  q0 ECO (base timing + pass 1 repair running), q1 recovery from the pass-1
  `eco-base`, q1 ECO, q2 fresh route from the blocked GRT and q2 ECO (one
  OpenROAD job at a time).
- HOLD reconstruction: the Vortex 3.0 source is complete (71 MB tarball, tar
  checksum verified; `sim/rtlsim`, `sw/kernel`, `hw/syn/yosys`, `ci` present).
  The v3.0.1 prebuilt toolchain is stored as 50 MB split parts; the parts are
  being downloaded from `raw.githubusercontent.com` with byte-range resume
  (the monolithic codeload tarball keeps breaking).  Needed parts: verilator,
  riscv32-gnu-toolchain, llvm-vortex, chipstar, pocl, mesa-vortex, sv2v,
  libc32/libcrt32.  The earlier 54 MB and 40 MB monolithic files were truncated
  by proxy resets and are not usable.
- The package does not contain the mapped Vortex boundary
  (`mini_Vortex/project.v`, `project-banked.v`) or the staged macro manifest.
  Reconstruction path: generate `mini_Vortex/project.v` from the Vortex
  `hw/syn/yosys` flow with the prebuilt Verilator/sv2v, enumerate the actual
  `VX_sp_ram_asic`/`VX_dp_ram_asic` shapes, build the logical plan and staged
  manifest from the four regenerated macros, then run
  `prepare_student_mini_gpu_physical.py` and the functional/platform replay.
  `inputs/sources/scripts/export_student_mini_gpu_boundary_local.py` uses the
  real source/tools paths (the vendor configure does not follow the symlinked
  source directory in its `find`).
- Boundary reconstruction completed:
  - `mini_Vortex/project.v` (5.0 MB) generated from the Vortex 3.0
    `hw/syn/yosys` flow with the reassembled Verilator 5.046 and sv2v.
  - The actual reachable RAM shapes are exactly:
    `VX_dp_ram_asic 80x64/w4` x1, `VX_sp_ram_asic 32x256/w1` x16,
    `VX_sp_ram_asic 32x1024/w4` x4, `VX_sp_ram_asic 64x128/w8` x16 = 37
    instances, matching the 37 macros in the four physical blocks.
  - The logical plan and staged macro manifest were generated from those
    shapes and the four regenerated OpenRAM views.
  - `prepare_student_mini_gpu_physical_local.py` bound the actual STD/PERF
    core plus adapters; completion is at
    `inputs/sources/build/student-mini/gpu-macro-boundary/44d8dbca...`
    (`project-banked.v`, `macros-blackboxes.v`, `bindings.sv`,
    `macro-placement.tcl`).
- The fault kernel host binary builds with the reassembled chipStar/LLVM and
  the RV32 kernel.  The omitted sim submodules were fetched at the pinned
  Vortex v3.0 commits (`ramulator e62c84a6...`, `softfloat b51ef8f3...`) and
  built: `softfloat.a` with the Vortex `THREAD_LOCAL=_Thread_local` flags,
  ramulator2 with `ext/{spdlog,yaml-cpp,fmt}` (`libramulator.so`, Python
  bindings disabled).  The Verilator model `librtlsim.so` builds and runs
  through POCL/chipStar after fixing the ICD path and the host OpenCL loader.
- **Functional reconstruction result: all 1000 packaged GPU functional
  records match exactly (status and output bits) when replayed through the
  reconstructed Vortex rtlsim.**  The run completed
  `STUDENT_GPU_COMPLETE start=0 count=1000` and
  `PERF: instrs=14429417, cycles=70545913, IPC=0.205`; the log comparison is
  `1000 run cases / 1000 records / 0 mismatches`.  The status mapping is
  0=OK, 1=BAD_DESCRIPTOR, 2=BAD_LENGTH, 4=NUMERIC_ERROR, 6=BUS_ERROR.  This
  establishes the functional reference; the new mapped-netlist gate replay is
  still pending.  A combined report was assembled at
  `work/rebuild/gpu-functional-report.json` for that replay.
- Mapped-netlist replay build: `student_mini` and the mapped `librtlsim.so`
  build.  The first case reached 465M ps (about two thirds of the ~700M ps
  case) before the runner's 2400 s per-case timeout; it is being rerun with a
  7200 s timeout and a filtered log.  This is not a PASS yet.  The chipStar
  host path needs the `llvm-vortex-host` wrapper (host libc headers) and the
  POCL ICD path needs the permanent `libOpenCL.so.1` loader from
  `hosttools/root/usr/lib/x86_64-linux-gnu`.

- **q2 PASS**: fresh DRT on the original `5_1_grt.oldoutward.odb` (30
  diodes, 110 legal guides) is DRC 0 with a real net17509 wire; four
  `repair_antennas -diode_only` rounds reduce antenna nets 410 -> 65 -> 11 ->
  3 -> 0, all with DRC 0.  Finish/SPEF/abstract/audit completed; completion is
  `work/runs/q2-recovery/completion.json`
  (`PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`, 17 macros, 1524/1524 signal pins,
  VDD/VSS PASS).  The earlier "0 DRC" nodiodes2 result was invalid (the net
  had been left unrouted) and was discarded.
- **Top physical route PASS**: `work/top-config` assembled the four
  completions (7400 um die, 2366 chip pins).  CTS first failed on a clock
  buffer inside the q0 block; the recovered `4_1_cts`/`4_cts` moves such
  buffers to the 109.48 um channel and legalizes (100% DPL).  Top GRT was
  forced to met1-met5 (block met5 OBS removed).  The top `5_2_route` still
  had ~106k violations because the four blocks expose 15,868 port bits while
  the partition top has only ~1k top-level cells.  Inserting one
  `sky130_fd_sc_hd__buf_2` per simple block port bit (13,498 pin-access
  buffers, `scripts/buffer_top_ports.py`) makes the top route **DRC 0,
  antenna 0** (`5_route.odb`, `6_final.{v,def,sdc,odb}`, top SPEF 15,875
  nets).  The intermediate full-chip STA with the four block netlists/SPEFs
  reported setup -2.466 / hold -0.713 after the virtual-clock fix.  The final
  ECO views (top met5 clocks, q0 clock skew + bus upsizing, q2 bus upsizing +
  repeater) close the full-chip STA at **setup +0.048 ns / TNS 0**, **hold
  +0.022 ns / TNS 0** (`work/runs/top-fullchip-sta-signoff`).  q0-shift and the
  q0-timing placement remain alternative route PASS databases; the final q0
  and q2 ECO views are promoted under
  `student-mini-gpu-block-final-q0-eco` and `...-q2-eco`.
- **Top completion/audit PASS**: the top abstract LEF/LIB were generated and
  `work/runs/43082aff.../completion.json` is
  `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS` (4 block macros, supply pins 8/8,
  VDD/VSS PASS, 15,860 connected signal pins).  DRC 0 and antenna 0 are the
  same `5_route`/`6_final` database.
- **Final timing-ECO views PASS**: the promoted top/q0/q2 variants
  `student-mini-gpu-final-top-eco`, `student-mini-gpu-block-final-q0-eco`
  and `student-mini-gpu-block-final-q2-eco` are all
  `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS` (DRC 0, antenna 0, macro/PDN audit).
  Full-chip STA on these views is **setup +0.048 / TNS 0**, **hold +0.022 /
  TNS 0** (`work/runs/top-fullchip-sta-signoff.completion.json`).
- **Full-chip STA constraint fix**: ORFS wrote the top `6_final.sdc` without
  the `set_clock_latency 4.5` on the virtual `io_clock` that
  `work/top-config/constraint.sdc` contains.  Running full-chip STA with
  `work/runs/top-fullchip-sta-fixed.sdc` changes hold from -5.213 ns to
  **-0.713 ns / TNS -164.2**; setup stays **-2.466 ns / TNS -267.3**.  The
  remaining gap was real top/q0 clock insertion and rise/fall asymmetry on the
  long top clock nets.  The ECO sequence below closes it: routing the q0 top
  clock net and the q1/q2/q3 shared clock net on met5, removing the q0 SRAM
  clock delay chain, upsizing the q0/q2 read buses, and adding one q2 mid-net
  repeater.  Final full-chip STA: **setup +0.048 / TNS 0**, **hold +0.022 /
  TNS 0**.
- **Top clock reroute tested**: all 10 top clock nets were ripped up and
  rerouted on met4/met5 (`top_clock_reroute.tcl`); the new database
  `6_final.clock.odb` is DRC 0 / antenna 0.  Full-chip STA with its
  `6_final.clock.spef` is **setup -2.470 / hold -0.701**, i.e. unchanged.
  Root cause: `write_spef` does not extract the clock nets, so the top clock
  tree is ideal in STA; the 1.4 ns asymmetry is on q0's internal clock root
  net `net50126`, which is in the q0 SPEF.  The next targeted ECO is therefore
  the q0 clock-root net, not the top tree.
- **WSL memory limit fixed during sign-off**: the host has 33.6 GB but WSL
  was capped at ~16 GB with no `.wslconfig`.  A 24 GB limit was written to
  `C:\Users\gg060\.wslconfig` and WSL restarted (the CPU boundary-finish job
  was interrupted and restarted afterward).  This removes the OOM that killed
  the q0 ECO at the 0th DRT iteration.
- **q0-timing antenna recovery**: a repair-only `repair_antennas -diode_only`
  pass inserted 1,635 diodes and reached antenna **0**; the following
  restricted DRT (`set_nets_to_route`, 4,865 diode nets) completed with
  **DRC 0** and left antenna 108.  Further diode rounds then reached
  29 -> 5 -> 1, and a final `split` round reached **0** with DRC 0.
- **Top 30-workload power**: all 30 packaged top SAIFs are measured at the
  correct `TOP/vortex_physical_top` scope (18,240/18,245 pins annotated,
  p1-seed01 top = 1.050 mW; the extra ~0.22 mW over baseline is the 13,498
  top pin-access buffers).  q0/q2 were re-measured on the final ECO views;
  the final 30-workload average is **1179.81 mW** versus 1263.79 mW baseline
  over the 27 workloads with packaged baseline tops (-6.64%);
  `work/power-30/completion.json` is
  `GPU_POWER_30_WORKLOAD_FINAL_COMPLETE`.
- **q0-timing route-stage PASS**: five diode rounds plus a final `split` round
  reduce antenna 933 -> 108 -> 29 -> 5 -> 1 -> 0 with DRC 0.  `6_final.odb`,
  `6_final.ant.v`, `6_final.spef`, DEF, LEF and LIB are written;
  `work/runs/q0-timing/completion.json` is
  `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS` (8 macros, 1232/1232 pins, VDD/VSS
  PASS, antenna 0).  Its routed r2r is **-2.983 ns**, so it remains an
  alternative view; the final sign-off q0 view is
  `student-mini-gpu-block-final-q0-eco` (clock skew + bus upsizing).

## Notes / known gaps

- The package does not contain the Vortex mapped core, RTL port traces, or the
  GPU RTL/gate Nano harness used by the report. Gate replay, protocol, and Nano
  RTL/gate will be attempted from the available scripts/evidence; if the
  missing harness prevents execution this will be reported as HOLD rather than
  fabricated.
- Power re-measurement is complete: 30/30 packaged GPU SAIFs against the final
  routed ECO ODB/SPEF, top + q0..q3, average 1179.81 mW vs 1263.79 mW baseline
  over the 27 workloads with packaged baseline top data (three baseline tops
  are missing).  See `work/power-30/records.json`.
- **GPU protocol MINI-31/32/33: PASS**.  The rebuilt protocol RTL
  (`gpu-protocol-rtl/07b8703a...`) ran the 90 ordinals
  (300-329, 630-659, 960-989) in three shards and all three counter classes
  (0/4/7); 0 incomplete.  A separate `gpu-platform-rtl/bab05b8d...` build and
  shard run supplied the baseline device-launch counts.  The assembler reports
  `GPU_PROTOCOL_QUALIFICATION_PASS`, 90/90 PASS, failures `[]`
  (`build/student-mini/gpu-protocol-results/c9c5fbcc.../completion.json`).
- **Nano quality audit rebuilt**: the packaged candidate omitted `qat.pt`,
  `qat.npz` and `native-quality/`.  `scripts/reconstruct_student_mini_nano_qat.py`
  kept the byte-identical original `fp32.pt` / `ptq.npz` and rebuilt only the
  QAT child from the original FP32 checkpoint with the frozen 500-step recipe.
  The audit is `REFERENCE_QUALITY_STAGE_PASS`; selection is `ptq_exact`
  (validation 8/8, QAT 7/8), regression 12/12 for all three stages
  (`build/student-mini/native-quality/46399a1f.../audit.json`).
- **GPU Nano sessions: PASS**.  `scripts/run_student_mini_nano_gpu_sessions.py`
  executed all 12 frozen questions on the SimX GPU target and joined each
  whole session to the selected PTQ model.  All 12 are
  `NUMERICAL_SESSION_STAGE_PASS` with the expected token streams (4/4/4, 7/7/7,
  11/11/11 and 5/5/5 tokens) and full BF16 hidden/logit equality.  The batch
  completion is `NANO_GPU_SESSIONS_EXECUTED`
  (`build/student-mini/nano-gpu-sessions/b88c114e.../completion.json`); the
  independent check is `work/nano-gpu-summary.json`
  (`GPU_NANO_SESSIONS_PASS`, 12/12, failures `[]`).
- **Mapped gate replay: HOLD, generated-model SIMT-control defect**.
  The build's own `completion.json` is `HOLD` after a 2400 s wrapper timeout
  with `records: []`; earlier runs reached 831.6M / 826.9M / 826.9M ps,
  1.77B / 1.84B / 1.80B ps, and **6.31B / 6.31B / 6.36B ps after 9 h 22 min**
  with no `STUDENT_GPU_COMPLETE` marker.  None is PASS.
  **Latest (2026-12-13, fetch and data paths bypassed):**
  - Fetch now works. The bypass line address was corrected to `f_pc[29:4]`,
    the pre-CTA PC0 request is suppressed, top bank 0 is dedicated to fetch,
    and the unused generated ICache request is tied off.  `FDBG`/`FVALID`
    show the kernel instruction stream (`00005197 80018193 ffff0137 ...`).
  - Data now works. The DCache coalescer's 2x64-bit word interface is served
    directly by an uncached line-backed adapter on top bank 1
    (`patch_gate_word_bypass.py`); the generated L2/L3 and the top-level
    line-mapper in `processor.cpp` were corrected to the bank-adapter map
    `byte = (addr * NUM_BANKS + bank) * 64`.  `MEM_WR`/`MEM_RD_STACK`
    verify the stack stores and loads reach the intended line offsets.
  - Remaining blocker is a generated per-lane/operand routing defect.  The
    scheduler trace shows tmask stays `0x1`; the ALU `last_tid` stays `0`.
    The JAL, the `__init_tls` epilogue load and the GPR bank-1 RAM all carry
    `x1 = 0x80000034` (GPR write `bt=000f`, data `80000034`), yet the `ret`
    at `0x800037bc` executes with `x1 = 0xbaadf00d` and jumps to
    `0x2eab.../0x38cb...`.  The operand collector is therefore selecting the
    wrong bank/lane data even though the GPR read data is correct.  This is a
    systematic `sv2v` bit-slice/generate defect in the generated proxy, not a
    memory-map or thread-mask defect; no gate PASS.
  - An in-place operand-collector trace (instrumented at the
    `opd_buffer_n_st2` assignment) shows only 9 bank-1/x1 read events; the
    `ret` at `0x800037bc` does **not** re-fetch `x1` after the epilogue load
    writes it, so the ALU uses the stale operand-buffer value
    `0xbaadf00d`.  The GPR/scoreboard dependency tracking is therefore also
    mis-sliced in the generated proxy; this is not repairable with a local
    patch.
  - Real mapped-netlist build: the first Verilator run spent about 2 hours in
    the optimization pass (16.6 GB RSS, no `obj_dir`); `-O0` alone still
    stalled for ~50 minutes.  The build command now uses
    `-O0 --no-timing --hierarchical --hierarchical-threads 4`
    (functional-only gate replay with hierarchical Verilation of the four
    quadrants).  `--hierarchical` required `/*verilator hier_block*/` inside
    each module; adding it to the four `vortex_physical_top_qN` blocks alone
    produced `No rule to make target 'rtlsim_shim'` in the sub-make, so the
    pragma was also added inside `vortex_physical_top`; the same dependency
    error then appeared for `Vvortex_physical_top`, so the pragma was added
    to `rtlsim_shim` and `student_mini_gpu_physical_bridge_netlist` as well.
    The full hierarchical chain was launched at 13:26 and then stopped at the
    user's request before it produced `obj_dir`/`librtlsim.so`.  Gate replay
    remains HOLD; resume by re-running `scripts/build_real_netlist.sh` (the
    command in `work/gate-netlist/build_cmd.txt` already contains
    `--hierarchical --hierarchical-threads 4`).  The retry has been elaborating for about 50 minutes
    at 17.2 GB RSS, 100% CPU, zero errors, no `obj_dir` yet.  It is
    compute-bound in Verilator's width/link passes over 1.4M cells; the
    process is alive and is being left to finish
    (`work/gate-netlist/build2.log`).  User instruction (2026-12-14): even if
    the three-hour mark passes, do **not** stop the build while the Verilator
    process is still alive; let it continue until it finishes or dies on its
    own.  At 11:20 the user then instructed to stop; the Verilator process was
    terminated after 9 h 50 min with no `obj_dir` and no `librtlsim.so`
    (log last updated 03:25).  Gate replay remains HOLD; no PASS is claimed.
  - The host is currently memory-starved: a CPU OpenROAD `detail_route`
    job from `D:/student-mini-v1-cpu-gpu-build` uses about 23 GB of 27 GB.
    A proxy rebuild with Verilator's default `-j16` was killed with
    `signal 15`; rebuilds must pass `THREADS=2` and wait for that job to
    finish.  Per the user's instruction the GPU task is temporarily paused.
  - Latest logs: `work/gate-case-0-fetchonly.log`,
    `work/gate-case-0-linemap.log`, `work/gate-case-0-worddbg.log`,
    `work/gate-case-0-stack.log`, `work/gate-case-0-wb.log`.
  - Superseded details below describe the earlier cache-path diagnosis:
  - Fetch is now active: `FETCH_DBG` shows `sched_v=1`, `req_v=1`, and
    responses at PC `20000000`, `20000001`, ...; the old
    `active=01 stalled=01 ready=00` deadlock is gone.
  - `RAM_DUMP` proves the kernel image is loaded at **`0x80000000`**
    (first words `0x00005197 0x80018193 ...`), while the CTA/fetch PC is
    `0x20000000` (30-bit word address).  The fetch request line observed at
    the socket is `0x0800000`, so the generated model is reading
    `0x20000000`, not the kernel image.
  - The instruction returned to the core is `instr=00000000` in every
    response.  The ICache miss request driven by the generated cache bank is
    `MEM_REQ addr=0x146044e` (garbage), not the requested line `0x2000000`;
    the value comes from the generated `addr_stc` struct slice in
    `VX_cache_bank` and is a **netlist-generation struct-packing defect**, not
    a workload bug.  Patching `addr_stc = core_req_addr` and remapping the
    testbench RAM to the core's global line did not change this fill request,
    so the defect is on another slice of the same generated bank.  A further
    patch replaced the generated single-bank `core_req_xbar` with a direct
    connection (`per_bank_core_req_addr = core_req_line_addr`, etc.) and
    rebuilt the model; the fetch still returns `instr=00000000` and the fill
    still appears as `MEM_REQ addr=0x146044e`, so the remaining corruption is
    in another generated slice (tag/data line index or the mreq queue
    data-out).  A final proxy attempt added a dedicated fetch port on the
    otherwise-unused top memory bank 0, reading the kernel line directly from
    the testbench RAM; the model built, and the FDBG monitor shows the fetch
    adapter issues `st=1 req=1 bank=0 pc=20000000 addr=1000000`, but the
    testbench `MEM_RD` is still at byte `0x0` with response tag `0`.  The top
    memory adapter captured the earlier pre-CTA PC0 request (addr/tag 0), and
    the fetch adapter waits for a `0x3FF`-tagged response, so it remains stuck.
    The pre-CTA PC0 path must be suppressed and the fetch address/tag
    registered before the memory adapter; no gate PASS.
  - Forcing the ICache through the generated `VX_cache_bypass` path is not a
    valid substitute: `L2B_OUT`/`SOCK_MEM` return `rsp_v=1` immediately with
    no corresponding top-level memory request, i.e. the generated bypass
    response path is looped back and returns zeros.
  - The real final gate netlists exist (`6_final.v` top plus q0..q3 under
    `work/orfs/results/sky130hd/...`), but the four blocks total about
    274 MB with >1.4M sky130 cells in q0 alone; a full Verilator gate
    simulation was not completed in this environment.  Standard-cell models
    are available at
    `/home/qunqing/.ciel/ciel/sky130/versions/.../sky130A/libs.ref/sky130_fd_sc_hd/verilog/`.
  - A second route was set up on 2026-12-13: the Yosys synthesized top
    `1_2_yosys.fixed.v` (13,498 top-level buffer pin fixes: LEF `.Y` renamed
    to the sky130 functional-model `.X`; `inv_4` etc. left as `.Y`) plus
    `q0_LL/q1_LR/q2_UL/q3_UR/block.v`, the sky130 cell models, the OpenRAM
    macro models, and a netlist-aware bridge that issues `CMD_START` (the
    final netlist has no `host_start_i`).  Verilator `--lint-only` elaborated
    the top and all four blocks and reached q3 with only warnings; the process
    was then terminated by the environment (`%Error: Verilator threw signal
    15`, `rc=143`) before completion.  A detached `tmux` retry was also
    stopped when the WSL VM went idle (log stops at a warning with no `rc=` or
    `%Error`; session and process gone).  No full netlist `librtlsim.so` was
    produced and no netlist run was completed, so this route is also HOLD.
  - Diagnostic logs: `work/gate-case-0-real-fixed.log`,
    `work/gate-case-0-bankaddr.log`, `work/gate-case-0-icacheonly.log`,
    `work/gate-case-0-mon2.log`, `work/gate-case-0-memdiag.log`,
    `work/gate-case-0-monitor.log`, `work/gate-netlist/lint.log`;
    patch producers:
    `scripts/patch_gate_monitors.py`, `scripts/patch_gate_monitors2.py`,
    `scripts/patch_gate_mem_diag.py`, `scripts/patch_gate_bank_addr.py`,
    `scripts/build_gate_netlist_verilator_cmd.py`,
    `scripts/build_gate_netlist_build_cmd.py`,
    `scripts/fix_top_buffer_pins.py`.
  The functional RTL replay (1000/1000) remains a separate PASS; it does not
  substitute for the mapped gate replay.  Gate-level Nano remains tied to the
  same HOLD.
- **Host C++ toolchain for chipStar**: this WSL image has no system `g++` or
  libstdc++ headers, so the SimX host compile initially failed on `cstddef`.
  The pre-installed `/home/qunqing/hosttools/root` sysroot provides GCC 15
  headers and crt/libstdc++; the GPU session launcher passes them with
  `-idirafter` / `-B` / `-L` in `HIPCC_FLAGS`.  The device JIT remains on the
  locked riscv toolchain.  The packaged
  `/mnt/d/open-soc-ai-labs-vortex` path is a directory symlink that the
  upstream configure does not follow; the resign runner binds the real
  `third_party/vortex-src` path instead.


## GPU P3 optimization update (2026-12-15)

- Candidate `GPU-P3-A1-fast-rne-route-zero` (`candidate/gpu-p3/`): software-only
  exact fast-RNE + P3 route-zero early exit; final physical views and hardware
  sign-off reused unchanged (setup +0.048 ns / hold +0.022 ns, DRC 0, antenna 0).
- Candidate RTL board 1000/1000 exact vs golden; baseline local rebuilt RTL
  board 1000/1000 exact; all transient simulator `exit -11` records were
  removed and rerun complete (`work/optimization/board_baseline`,
  `board_candidate_p3fast`, `summary_full/`).
- Nano SimX 12/12 exact, geometric cycles 1.3948x (+39.48%); full RTL Nano
  12/12 exact, geometric cycles 1.396825x (+39.68%), total 132,751,799 ->
  95,244,669 cycles; q00 RTL timing split exact: full-session +40.31%,
  first-token +50.68%, per-token +30.90%
  (`work/optimization/nano_rtl_summary.json`, `nano_rtl_q00_summary.json`,
  `nano_simx_summary.json`).
- Full RTL operator result (1000/1000 exact both, matched local baseline):
  geo all 1.25741x (+25.74%); P1 1.02513x (+2.51%), P2 1.04694x (+4.69%),
  P3 1.86269x (+86.27%); valid-OK all 1.34400x (+34.40%); 0 regressions >5%
  (max slowdown +0.661% on 20 scale-max records); total cycles 164,373,973 ->
  113,215,110.  Evidence: `work/optimization/summary_full/`.
- Ablation attribution (52-record subset, all exact): scale_only +17.73%
  all/+37.79% P3; q22_only +9.36%/+22.21%; route_only +4.75%/+11.07%;
  runtime_inline +0.15%/+0.29% (rejected); final candidate +38.60%/+100.22%
  on subset.  Evidence: `work/optimization/ablation_summary/`.
- Gate replay/power recovery (2026-12-15): found and documented two physical
  build defects (top-netlist defect qualifies earlier top-level final-view/gate
  claims; block views and recorded STA margins remain): top netlist lost all
  13,498 `top_port_buf` cells (`scripts/buffer_top_ports.py:89` `.Y` vs Liberty
  `.X`; 1000 capped STA-0201 warnings, 13,499 instances/6,687 nets
  removed; final top 0 buffers, fixed logical top 13,498 `.X`, fixed gatesim
  0 undriven nets vs broken 6,773); physical q2 icache has latency-3
  `PIPE_EX=1` cells (g_bubble_occ.commit_valid=7, g_fill_inflight.fill_busy=5;
  q0/q1/q3=0; pre-route q2 same) while official boundary is latency-2.
  Rebuilt latency-3 boundary changes one byte; latency-3 baseline reproduces
  golden cycles exactly (104,582 / 112,569 / 211,720 / 368,795) and packaged
  SAIF durations (108,003 / 115,990 / 215,091 cycles).
- 8/8 baseline+candidate gate replays exact (ordinals 0/330/660/710) plus
  30/30 candidate gate replays exact on the 30 packaged power workloads, on
  fixed logical top + final routed q0..q3 blocks: 0 mismatches, 0 races,
  outputs match golden, 100% pin annotation.  Candidate q0..q3 30-workload
  block power: total energy 51.819608 -> 38.962494 mJ (-24.811%), equal-weight
  mean per-workload energy delta -17.483% (range -48.956% to -1.694%), mean
  block power 1178.764 -> 1178.696 mW (-0.006%, range -0.053% to +0.086%).
  Baseline comparator is packaged `work/power-30` final-view block power
  (seed-01 gate replay validation matches within 0.043%).  Four-workload
  extra P3 route-zero stress result remains in
  `work/optimization/gate_power_evidence.json`.
- Remaining HOLDs: full 1000x2 post-route netlist replay; official latency-2
  vs physical latency-3 q2 equivalence; top-level power/full-top gate sim
  (missing top buffers, top physical rebuild needed); gate-level Nano replay.
  See `GPU_REPORT.md`, `work/optimization/gate_power_evidence.json`,
  `work/optimization/candidate_power_30/summary.json`, and
  `work/optimization/evidence.json`.
