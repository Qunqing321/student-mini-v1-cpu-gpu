# 新 10×10 routed top B3 时序方程与条件（2026-12-15）

> **历史归档说明（2026-12-18）**：本文件为 v2final 闭环前的历史过程/中间状态记录，其中的 HOLD / FAIL / in-progress / 待完成 仅为当时状态，不再代表当前交付。当前最终状态为 **PROMOTE**：v2final top/25 bank 物理签核 PASS，routed-gate weather 1000/1000 + q00..q11 12/12 sessions PASS，D.3 v2 五变体 PASS，D.5 v2final 30-window power PASS。最终口径见 `candidate_nano_sw_report.md`、`evidence_map.md`、`../release-entry.json`。


本文件记录 **10×10 mm flopmap full-SoC routed top** 的时序方程与条件；
旧 10 ns CPU top / 旧 12 ns SRAM-macro fullsoc 的方程仍见
`b3_timing_equations.md`，两套不能混用。

约束：`boundary-10/5_route.sdc`，`core_clock = 1000 ns (1 MHz)`。
报告：`fullsoc-trace-routed10/sta_setup.rpt`、`sta_hold.rpt`（基于
`6_final.odb` + `6_final.spef` 的独立 STA）。
当前签核状态仍是 **HOLD / 未完成最终签核**。

## 1. Setup 最差路径（1 MHz）

路径：`boundary_VexRiscv.dBusWishbone_DAT_MOSI[19]$_DFFE_PP_/Q`
→ `_1212105_` (`nand2_1`)
→ `_1212321_` (`o21ai_0`)
→ `data_mem_grain14[151][3]$_DFFE_PP_/D`

- 发射沿：`core_clock` rise edge = **0.00 ns**
- 发射时钟路径（`sys_clk` 输入到 launch FF `/CLK`）：**6.54 ns**
- launch FF `edfxtp_1` `/CLK -> /Q`：**73.19 ns** → time 79.72 ns
- 数据路径组合级/连线（condensed report 分段）：
  - `Q -> _1212105_/Y`（`MOSI[19]` net + `nand2_1`）：74.10 ns
  - `_1212105_/Y -> _1212321_/Y`（`_0898666_` net + `o21ai_0`）：452.82 ns
  - `_1212321_/Y -> data_mem.../D`（endpoint net）：35.01 ns
- **data arrival = 641.66 ns**（报告原值）
- 捕获沿：`core_clock` rise edge = **1000.00 ns**
- 捕获时钟路径（`sys_clk` 到 capture FF `/CLK`）：+7.08 ns → **1007.08 ns**
- clock reconvergence pessimism：**0.00 ns**
- library setup time：报告 Delay 列 **-20.68 ns**
- **data required = 1007.08 - 20.68 = 986.40 ns**
- **setup slack = 986.40 - 641.66 = +344.74 ns（MET）**

与 `sta_setup.rpt` 末行 `344.74 slack (MET)` 一致。

## 2. Hold 最差路径（1 MHz）

路径：`boundary_VexRiscv.dataCache_1._zz_ways_0_datasymbol_read[1]$_DFFE_PP_/Q`
→ `boundary_VexRiscv.dataCache_1.stageB_dataMux[1]$_DFFE_PN_/D`
（中间无组合逻辑；net 为单段电阻 46.902 Ω、总电容 0.0021435 pF，
树 Elmore 约 0.0000503 ns）

- 发射时钟路径：**6.53 ns** 到 launch FF `/CLK`
- launch FF `/CLK -> /Q`：**0.32 ns** → time 6.85 ns
- launch Q 到 capture D 的 net delay：约 **0.00 ns**（四舍五入）
- **data arrival = 6.85 ns**
- 捕获时钟路径：**6.96 ns** 到 capture FF `/CLK`
- clock reconvergence pessimism：**0.00 ns**
- library hold time：报告 Delay 列 **-0.11 ns**
- **data required = 6.96 - 0.11 = 6.85 ns**
- **hold slack = 6.85 - 6.85 = 0.00 ns（VIOLATED）**
  - `sta_hold.rpt` 两位小数显示 `0.00 slack (VIOLATED)`；
  - `hold_eco.log` 的 `repair_timing -hold` 内部值：**WNS = -0.001 ns，TNS = -0.001 ns，
    1 endpoint**（`stageB_dataMux[1]$_DFFE_PN_/D`）。
- hold 尚未修复，不能写成 MET。

## 3. 条件与口径

- 新 10×10 route：**1 MHz（1000 ns）**，sky130hd tt 25 °C，1.8 V。
- 新 route 目前只有 **vectorless** `report_power`：total **18.2 mW**
  （Sequential 9.99 / Clock 8.08 / Combinational 0.123 / Macro 0 mW）；
  见 `routed10_power_summary.json`。
- 旧 10 ns CPU top 的 30-seed workload SAIF 功耗（例如 P3 mean ≈178.027 mW，
  100 MHz）**不是**新 10×10 route 的实测，不能混用；新 route 的 30-seed workload
  SAIF/功耗/能耗对比尚未生成。
- 正确性口径：
  - RTL boundary replay：1000/1000 条、12/12 Nano token 已有独立证据；
  - routed gate netlist 的 1000 条逐周期回放：后台运行中，完成前不写成 gate PASS；
  - 新 route 物理签核仍缺 hold 修复、antenna（36,768 pin violations）、
    `PSM-0069 bank_24/VDD`、`6_final.sdc`，因此 `HOLD` 不变。

## 4. Hold ECO 副本补充（2026-12-15 追加）

- 原 `6_final.*` 签核对象的 hold 仍为 **0.00 ns (VIOLATED)**（WNS -0.001 ns）。
- 在独立复制的 `5_2_route.odb` 上运行 `repair_timing -hold` 成功插入 **1 个 hold
  buffer**：`hold_after.rpt` 的 min path slack 变为 **+0.08 ns (MET)**（新最差路径
  `execute_to_memory_MEMORY_STORE_DATA_RF[28]` → `writeBack_storeData[28]`），
  输出 `/home/qunqing/routed10_eco/5_2_route_hold.odb`（SHA `966d622c...`）。
- 该 ECO 尚未重新 detailed route / 提取 SPEF / 生成 GDS / 重跑 `6_report`，所以
  只能作为“hold 可闭合”的预研证据；**不能**把原 route 写成 hold MET 或最终签核 PASS。
  详见 `routed10_eco_status.md`。

## 5. Hold ECO + 手动布线后的提取 STA 结果（2026-12-15 追加）

- 在 `5_2_route_hold.odb` 副本上手动完成 2 条 net 的布线得到
  `test_enc_full.odb`，经 RCX 提取（464,469 nets，3,760,295 rsegs）与提取后 STA：
  - setup +344.74 ns (MET)；
  - hold +0.08 ns (MET)，新最差路径
    `execute_to_memory_MEMORY_STORE_DATA_RF[28]` → `writeBack_store_data[28]`。
- 仅作为 ECO 副本验证；原 6_final 签核对象/PSM/antenna/GDS/6_final.sdc 仍未闭合，
  整体仍 HOLD。

