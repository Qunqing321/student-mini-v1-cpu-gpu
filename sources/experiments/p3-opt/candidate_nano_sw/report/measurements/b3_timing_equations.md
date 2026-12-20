# B3.1 时序方程（candidate_nano_sw · v2final 当前对象）

对象：**v2final 10 ns / 100 MHz CPU top**（25 个 v2final registered banks + 12 个 SRAM macros；netlist SHA `bf20c2f4...`）。
来源：`logs/nanosw_v2final_6_finish.rpt`（v2final OpenSTA `report_checks`；SHA-256 `90d4cb812bdf9bd94771490739b9e539b728880a4e219f302c54a3fc14225354`）与 `physical/top_physical_results.json`（setup **+0.759638 ns** / hold **+0.254039 ns** / DRC 0 / antenna 0 / PSM clean）。

## 1. v2final 10 ns / 100 MHz top 最差 setup 路径

`Path Group: core_clock`，`Path Type: max`
路径：`data_mem_quad0.0.0.storage → VexRiscv.dBusWishbone_DAT_MISO_regNext[19]$_SDFF_PP1_`

- 发射沿：`core_clock` falling edge = **5.00 ns**
- 发射时钟路径到 `data_mem_quad0.0.0.storage/clk1`：5.00 → **7.11 ns**（+2.11 ns）
- SRAM macro `clk1 -> dout1[19]`：+**0.34 ns** → **7.45 ns**
- 数据路径 `dout1[19] -> ... -> D`：7.45 → **12.18 ns**（+**4.73 ns**，其中 11 级单元延时 3.84 ns、连线延时 0.88 ns）
- **data arrival = 12.18 ns**
- 捕获沿：`core_clock` rising edge = **10.00 ns**
- 捕获时钟路径到 endpoint `/CLK`：10.00 → **13.02 ns**（+3.02 ns）
- CRPR = 0.00 ns；library setup time = **−0.08 ns**
- **data required = 13.02 − 0.08 = 12.94 ns**
- **setup slack = 12.94 − 12.18 = +0.76 ns**（JSON 汇总 **+0.759638 ns**）

## 2. v2final 10 ns / 100 MHz top 最差 hold 路径

来源：同一 `logs/nanosw_v2final_6_finish.rpt`（`Path Type: min`，`Path Group: core_clock`）
路径：`build_soc_coursesimsoc_dfi_p0_rddata_valid → build_soc_coursesimsoc_sdram_rddata_status[117]$_SDFFE_PP0P_`

- input external delay = **0.50 ns**
- 输入到 D 的路径延时 = **2.64 ns**
- **data arrival = 0.50 + 2.64 = 3.14 ns**
- 捕获时钟路径到 endpoint `/CLK` = **2.94 ns**；CRPR = 0.00 ns；library hold time = **−0.05 ns**
- **data required = 2.94 − 0.05 = 2.89 ns**
- **hold slack = 3.14 − 2.89 = +0.25 ns**（JSON 汇总 **+0.254039 ns**）
- （同报告 reg-to-reg 最差 hold 路径为 `VexRiscv.dataCache_1.stageB_mmuRsp_physicalAddress[22] → _1796_[12]`，slack **+0.36 ns**，比整体最差 hold 路径更宽裕。）

## 3. 结论（与 v2final 报告一致）

- v2final 10 ns top：setup **+0.759638 ns**，hold **+0.254039 ns**，DRC 0，antenna 0，PSM clean（`physical/top_physical_results.json`）。
- data arrival/required 与 `logs/nanosw_v2final_6_finish.rpt` 的四舍五入值一致（报告展示到 0.01 ns：12.18 / 12.94 / +0.76；3.14 / 2.89 / +0.25）。

## 历史附录

旧 v1canonical 10 ns top（setup +0.290046 / hold +0.202292 ns）与旧 12 ns fullsoc（setup +0.071342 / hold +0.345554 ns）的旧版 B3.1 方程保留在 git 历史中，只作历史路径分析；当前评分与报告主文以本节 v2final 数值为准。

## 4. Fmax 口径说明

- 由 10 ns 签核 setup slack `+0.759638 ns` 保守推得最小周期 `10 - 0.759638 = 9.240362 ns`，对应 `Fmax = 108.22 MHz`（`physical/top_physical_results.json` 的 `fmax_hz = 108,220,868.4` 即此口径）。
- 原始汇总日志 `report/logs/nanosw_v2final_6_finish.rpt` 中 OpenSTA `report_clock_min_period` 行同时打印 `core_clock period_min = 9.06 fmax = 110.37`；该命令给出的是较乐观的独立估计，和 10 ns 签核最差 setup slack 不直接相等。为避免口径混用，报告与 JSON 统一采用保守的 108.22 MHz，原始日志保留不改。
