# 新 10×10 routed flopmap top 物理/STA 状态（2026-12-15）

> **历史归档说明（2026-12-18）**：本文件为 v2final 闭环前的历史过程/中间状态记录，其中的 HOLD / FAIL / in-progress / 待完成 仅为当时状态，不再代表当前交付。当前最终状态为 **PROMOTE**：v2final top/25 bank 物理签核 PASS，routed-gate weather 1000/1000 + q00..q11 12/12 sessions PASS，D.3 v2 五变体 PASS，D.5 v2final 30-window power PASS。最终口径见 `candidate_nano_sw_report.md`、`evidence_map.md`、`../release-entry.json`。


本文件只记录新路径的实测状态，不把旧 10 ns CPU top / 旧 12 ns fullsoc 的数字混入。
当前状态：**HOLD / 未完成最终签核**。

## 设计

- 设计：`cpu_student_mini_physical_top_asic`，`boundary-10` variant。
- routed netlist：`/home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/cpu_student_mini_physical_top_asic/boundary-10/6_final.v`
  - SHA-256: `c551967d4158a99c0e8bc4f5f1196a748f11b0f4a41313050b5166772fbb3966`
  - size: 100,267,863 bytes
  - 483,829 个 `sky130_fd_sc_hd__*` 单元；25 个 ROM bank；无 SRAM macro。
- 约束：`5_route.sdc`，core_clock = **1000 ns (1 MHz)**；独立 STA 用 `6_final.odb` + `6_final.spef`。
- 面积：OpenROAD `report_design_area` = **17,243,317 µm²**（17% utilization）。
- die：10,000 × 10,000 µm。

## 物理产物

- GDS：`boundary-10/6_final.gds`
  - bytes: 2,161,245,606
  - SHA-256: `4cb82713243dc0d23b8fd891a80296003830d6faf2cbb851fc6e40ad8092e5c0`
- DEF：`boundary-10/6_final.def`
  - bytes: 2,225,730,550
  - SHA-256: `7294e7377485c2bd770b2fbaaf59ac7f1be91a0154734d3443337ee78859b42a`
- 信号 DRC：`5_route_drc.rpt` **0 violations**（detailed route 最终 iteration 0）。
- 天线：`6_report` / antenna check **36,768 pin violations**（post-DRT 未修复；旧报告中 antenna 0 是旧 10 ns SRAM-macro top 的数字，不适用于本设计）。
- 电源连接：`6_report` 失败于 `PSM-0069 Check connectivity failed on VDD`；日志实际包含 **25 条 PSM-0039**（`bank_00/VDD` … `bank_24/VDD` 全部报未连接）和 **400 条 PSM-0038**（met4 上未连接 VDD shape）；`6_final.sdc` 未生成。

## 独立 STA（`sta_setup.rpt` / `sta_hold.rpt`）

- setup worst path：`boundary_VexRiscv.dBusWishbone_DAT_MOSI[19]$_DFFE_PP_` → `data_mem_grain14[151][3]$_DFFE_PP_`
  - data arrival = 641.66 ns，data required = 986.40 ns
  - **slack = 986.40 - 641.66 = +344.74 ns (MET)**
- hold worst path：`dataCache_1._zz_ways_0_datasymbol_read[1]$_DFFE_PP_` → `dataCache_1.stageB_dataMux[1]$_DFFE_PN_`
  - data arrival = 6.85 ns，data required = 6.85 ns
  - **slack = 6.85 - 6.85 = 0.00 ns (VIOLATED)**（未完成 hold 修复/ECO）
- 上述方程数值与 `sta_setup.rpt` / `sta_hold.rpt` 一致；旧报告 B3.1 的 10 ns/12 ns 方程仍只适用于旧物理实现。

## 新 route 的 vectorless 功耗（OpenROAD `report_power`）

- 报告：`/mnt/d/student-mini-v1-cpu-gpu-build/fullsoc-trace-routed10/newroute_power.rpt`
- 条件：1 MHz（1000 ns）、sky130hd tt 25 °C、1.8 V；**vectorless**（不是 30-seed workload SAIF）
- 总功耗：**18.2 mW**
  - Sequential 9.99 mW（54.9%）
  - Clock 8.08 mW（44.4%）
  - Combinational 0.123 mW（0.7%）
  - Macro 0（该报告未计 ROM bank 内部功耗）
- 这只能补新 route 的 vectorless 参考；旧的 30-seed workload power/energy（178 mW）属于旧 10 ns top，不能写成新 route 的实测。

## 与旧报告的关系

- 旧 B1/B3 手算和 STA 数字（`+0.290/+0.202 ns`，12 ns fullsoc `+0.071/+0.346 ns`）只适用于旧 10 ns CPU top / 12 ns SRAM-macro fullsoc；
  它们不是本文件新 route 的签核数字，也不能用于 D.2 的有效晋升。
- 本 route 的 `6_final.v` 正在做 routed gate 逐周期 1000 条回放；完成后其原始日志与 summary 会放在 `fullsoc/routed10_*`。
- 仍需：hold 修复/ECO、antenna 修复、PSM/VDD 修复或重新 PDN、生成 `6_final.sdc`、统一 100 MHz/1 MHz 条件，以及新 route 的功耗/面积/能耗对比（D.5）。

## 新 route 的 SPEF/手算/B1-B3 补充（2026-12-15）

- 独立 STA 与手算对照已单独整理：
  - `report/measurements/routed10_b1_handcalc.md`
  - `report/measurements/routed10_b3_timing_equations.md`
  - `routed10_spef_stats.json` / `routed10_elmore_stats.json` / `routed10_elmore_path.json` / `routed10_cell_caps.json` / `routed10_power_summary.json`
  - `routed10_logic_effort_vs_sta.csv` / `routed10_elmore_vs_spef.csv` / `routed10_b1_summary.json`
- `6_final.spef`（1.1 GB）：**464,318 nets**，总电容 **14,093.621947 pF**，最大单网 `boundary_VexRiscv.dBusWishbone_DAT_MOSI[17]` = 11.5483 pF。
- 最差 setup 路径的关键 net：
  - `boundary_VexRiscv.dBusWishbone_DAT_MOSI[19]`：total C 11.0389 pF，4758 段 R，2054 sinks；到 `_1212105_/A` 的树 Elmore = 20.3746 ns（朴素 `ΣR*C/2` 为 659.15 ns，高估 32.4×）；
  - `_0898666_`：total C 0.0651248 pF，4 sinks；树 Elmore = 0.001993 ns；
  - `build_soc_coursesimsoc_data_port_dat_w[115]`：total C 3.39971 pF，1281 段 R，512 sinks；到 capture `/D` 的树 Elmore = 20.899222 ns，STA endpoint net delay = 35.01 ns（Elmore **-40.3%**）。
- 逻辑努力手算（2 级组合逻辑，τ=0.10466 ns 校准）：`nand2_1` 手算 4.565 ns vs STA 合并段 74.10 ns（**-93.8%**）；`o21ai_0` 手算 522.355 ns vs STA 合并段 452.82 ns（**+15.4%**）。原因：flopmap 未缓冲大扇出树 + 慢 input slew + 分布式 RC，逻辑努力模型未建模。
- 新 route vectorless 功耗 18.2 mW（1 MHz）对应全 SPEF 电容的 αCV²f 系数 **45.6633 mW·α**；若用总电容反推均匀等效 α≈0.3986，但 clock 单独占 44.4%，不是 workload SAIF。详见 `routed10_power_summary.json` 与 `routed10_b1_handcalc.md`。

## Hold ECO 预研状态

- 只读 hold 基线与 `repair_timing -hold` 预研记录见 `report/measurements/routed10_eco_status.md`；
- `repair_timing -hold` 识别到 **1 endpoint**（`stageB_dataMux[1]$_DFFE_PN_/D`，WNS **-0.001 ns**，TNS **-0.001 ns**）；
- 在 resizer/legalization 阶段该 OpenROAD 进程 RSS 升到约 13.9 GB 且继续增长，为保护后台 routed gate 回放（28 GB WSL 上限）主动中止；**没有得到修复后的 DB/报告，hold 仍未修复**；
- 后台 routed gate 回放继续运行（mismatches=0），未受影响。

## OpenROAD route metrics（来自 `boundary-10/5_2_route.json` / `4_1_cts.json`）

- 详细布线迭代到第 11 轮 DRC 0；`detailedroute__route__net` = 464,468（signal）+ 2 special。
- 最终详细布线 wirelength metric = **82,253,349**（OpenROAD DEF 单位，约 82.25 m）；vias = **4,964,338**（全部 singlecut）。
- antenna：`detailedroute__antenna__violating__nets` = **11,025**，`__pins` = **36,768**。
- CTS：`cts__design__instance__count__hold_buffer` = **1,636**；`cts__utilizatin__before__dpl` = **17.37%**；CTS estimated wirelength metric 61,710,200，detailed route 后升至 82,253,349。
- 说明：CTS 阶段插过 1,636 个 hold buffer，但详细布线后独立 STA 仍出现 1 个 hold endpoint（WNS -0.001 ns），说明 route/CTS 后仍需最终 hold 闭合。

## PSM/VDD 精确日志修正

`6_report.log` 中：
- `PSM-0038`（unconnected shape on net VDD, layer met4）：**400** 条；
- `PSM-0039`（unconnected instance `<bank>/VDD`）：**25** 条，覆盖 `bank_00/VDD` 到 `bank_24/VDD` 全部 25 个 ROM bank，不只是 `bank_24`；
- 最终错误：`[ERROR PSM-0069] Check connectivity failed on VDD.`（`final_report.tcl:61`）。

## Hold ECO 副本（独立于 6_final 签核对象）

- 原 route 的独立 STA hold 仍为 **0.00 ns (VIOLATED)**（`sta_hold.rpt`）。
- 在 `5_2_route.odb` 副本上 `repair_timing -hold` 插入 1 个 hold buffer 后，
  `hold_after.rpt` 最差 min slack = **+0.08 ns (MET)**；输出
  `/home/qunqing/routed10_eco/5_2_route_hold.odb`（SHA `966d622c...`）。
- 该副本未重跑 detailed route / SPEF / GDS / 6_report，因此不是最终签核；
  antenna、PSM/VDD、`6_final.sdc` 仍 open。详见 `routed10_eco_status.md`。

