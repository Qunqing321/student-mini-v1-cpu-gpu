# B1 模型与仿真对照（candidate_nano_sw 手算草稿）

数据来源（全部来自 `candidate_nano_sw` 自己的物理实现和功耗记录）：

- `logs/nanosw_6_finish.rpt`：10 ns CPU top 的 OpenSTA `report_checks` / `report_power`
- `logs/fullsoc_6_finish.rpt`：12 ns full SoC 的 OpenSTA `report_checks` / `report_power`
- `physical/top_physical_results.json`、`physical/fullsoc_physical_results.json`
- `power_activity_results.json`
- WSL 中的 `nanosw/6_final.spef`（127 MB）、`fullsoc/6_final.spef`（158 MB）
- `measurements/sta_path_stages.csv`、`measurements/b1_logic_effort_vs_sta.csv`、`measurements/b1_elmore_vs_spef.csv`、`measurements/b1_power_alpha_cv2f_data.csv`

> 注意：不使用 C1 的 +0.148/+0.208 ns，不使用 C1 的 E2/F2/F1 数据。

## B1.1 逻辑努力逐级估算 vs STA

方法：取 10 ns top 最差 setup 路径 `data_mem_quad0.0.0.storage -> VexRiscv.dBusWishbone_DAT_MISO_regNext[22]`（Path Group `core_clock`，Path Type `max`，slack **+0.29 ns**），对宏输出后的 12 级数据路径逐级取：

- 单元类型 → 近似逻辑努力 `g`、寄生 `p`（buf/clkbuf/inv: g=1,p=1；mux2: g=2,p=2；AOI/OAI 复合门: g=2.5,p=2）；
- 输入电容 `Cin` 来自 sky130hd liberty `sky130_fd_sc_hd__tt_025C_1v80.lib`（pin capacitance）；
- 负载 `Cout` 来自 STA 路径的 `Cap` 列；
- `h = Cout / Cin`，`f = g*h`，`d_model = τ (p + f)`；
- τ 用本路径 STA 单元延时总和 3.59 ns 校准（τ = 0.0088 ns），再逐级比较。

结果文件：`measurements/b1_logic_effort_vs_sta.csv`

汇总：
- STA 12 级单元延时合计：**3.59 ns**
- STA 宏输出到端点的数据路径总延时：**4.68 ns**（其中连线延时约 1.09 ns）
- 手算逐级总延时（校准后）：3.59 ns；与 STA 单元延时和一致，但未包含 1.09 ns 连线延时，整体路径低估约 **23.3%**
- 逐级误差明显：`net19540` 对应的 buf_6 级手算显著偏大（把大连线电容当作门负载）、AOI/OAI/高输入摆率级手算偏小（逻辑努力未建模 slew）；详细误差见 CSV 的 `err_pct` 列

## B1.2 长连线 Elmore vs SPEF 抽取延时

方法：对同一条关键路径上的数据网络，在 `6_final.spef` 中取 `*D_NET` 的总电容 `C_total` 与 `*RES` 电阻之和 `R_total`，按分布 RC 近似：

```text
Elmore ≈ R_total * C_total / 2
```

再与 STA 路径中“驱动输出时刻 → 下一级输入到达时刻”的净连线延时逐网比较。结果：`measurements/b1_elmore_vs_spef.csv`

10 ns top 关键路径摘要：

| net | C_total (pF) | R_total (Ω) | R*C/2 (ns) | STA net delay (ns) | 误差 |
|---|---:|---:|---:|---:|---:|
| net19540 | 0.457188 | 3058.849 | 0.6992 | 0.63 | +11.0% |
| net19035 | 0.363116 | 2547.902 | 0.4626 | 0.37 | +25.0% |
| net19541 | 0.121744 | 535.736 | 0.0326 | 0.05 | -34.8% |
| _14722_ | 0.166189 | 548.906 | 0.0456 | 0.04 | +14.0% |

全路径汇总：
- 10 ns top：Elmore 合计 **1.24 ns** vs STA 连线延时合计 **1.09 ns**（+13.8%）
- 12 ns fullsoc：Elmore 合计 **0.419 ns** vs STA 连线延时合计 **0.51 ns**（-17.8%）

偏差原因：`R*C/2` 假设均匀分布 RC，实际 SPEF 每网有多个分段（如 net19540 有 29 个电阻段、251 个电容项），且 STA 还包含输入 slew/负载整形；小 RC 网被报告四舍五入到 0.00/0.01 ns。

## B1.3 αCV²f 功耗手算 vs 功耗报告

数据来自 `power_activity_results.json` 与 `logs/nanosw_6_finish.rpt` 的 `report_power`：

- 功耗角：sky130hd tt, 25 °C, 1.8 V, 100 MHz（`corner`、`frequency_hz`）
- SPEF 全部网络电容总和（`6_final.spef` 的 `*D_NET` 求和）：**1120.47 pF**（59142 nets）
- P1 seed1 窗口：`rtl_cycles_counter=12938`，`total_toggles=124,810,176`，`total_pins=417,140`
  - 平均翻转率 α = total_toggles / (total_pins × cycles) = **0.023126 toggles/pin/cycle**
- αCV²f 手算（只按 SPEF 线电容、平均翻转率）：
  ```text
  P = α C V² f
    = 0.023126 × 1120.47e-12 F × (1.8 V)² × 100e6 Hz
    = 8.40 mW
  ```
- 功耗报告（10 ns top，去掉无表征 Macro internal 组）：
  - 动态总 = Sequential 76.8 mW + Combinational 6.74 mW + Clock 84.7 mW = **168.24 mW**
  - 其中 switching = 0.764 + 4.52 + 38.0 = **43.28 mW**
  - 手算 8.40 mW 约为 switching 的 19.4%
- 原因：αCV²f 用平均 toggles/pin 掩盖了始终翻转的时钟网络（Clock 占 84.7 mW，其中 switching 38.0 mW），且 SPEF `PIN_CAP NONE` 不含单元内部功耗/引脚电容；Sequential internal 76.0 mW 为主要内部功耗，不能由线电容 αCV²f 估算。
- 工作负载总功耗对比（P1 seed1）：`total_mw = 178.014 mW = top_mw 169.753 + rom_banks_mw 8.261`；vectorless top 168.24 mW，差 +0.9%（主要用于报告区分 vectorless 与 workload 两种口径）。

结果文件：`measurements/b1_power_alpha_cv2f_data.csv`

## B1.4 解释偏差（数据支持）

| 偏差 | 数值 | 原因与数据 |
|---|---:|---|
| 逻辑努力模型 vs 10 ns 数据路径总延时 | 手算 3.59 ns vs STA 4.68 ns，低估 **23.3%** | 手算按单元延时之和校准，未计连线；STA 连线延时 1.09 ns，其中 net19540 单网 0.63 ns（SPEF R=3058.8 Ω, C=0.457 pF） |
| Elmore vs 10 ns STA 连线延时 | 1.24 vs 1.09 ns，偏高 **+13.8%** | `R*C/2` 均匀分布假设；net19035 +25.0% 因多段 RC |
| Elmore vs 12 ns fullsoc 连线延时 | 0.419 vs 0.51 ns，偏低 **-17.8%** | 小 RC 网报告精度 0.01 ns，且负载/输入摆率效应 |
| αCV²f 线电容手算 vs 报告 switching | 8.40 vs 43.28 mW，仅 **19.4%** | Clock switching 38.0 mW 未被平均翻转率计入；Sequential internal 76.0 mW 不在 αCV²f 线电容项内 |
| vectorless top vs workload top | 168.24 vs 169.75 mW，差 **+0.9%** | 活动窗口不同（uniform vs 真实 SAIF），量级吻合 |
