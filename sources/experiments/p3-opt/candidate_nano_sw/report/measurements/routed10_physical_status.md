# 新 10×10 routed flopmap top 物理/STA 状态（2026-12-15）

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
- 电源连接：`6_report` 失败于 `PSM-0069 Check connectivity failed on VDD`，报告 `bank_24/VDD` 未连接；`6_final.sdc` 未生成。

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
