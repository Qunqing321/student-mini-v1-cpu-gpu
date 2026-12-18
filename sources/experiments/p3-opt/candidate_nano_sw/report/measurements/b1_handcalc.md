# B1 模型与仿真对照（candidate_nano_sw · v2final 当前对象）

> 对象：**v2final 10 ns CPU top**（25 个 v2final registered ROM banks + 12 个 OpenRAM SRAM macro；netlist SHA `bf20c2f4...`；SPEF SHA `1c9aeabf...`；签核 setup **+0.759638 ns** / hold **+0.254039 ns** / DRC 0 / antenna 0 / PSM clean）。本文所有主表数值均来自 v2final `6_finish.rpt` 与 v2final `6_final.spef`；旧 v1canonical 10 ns / old fullsoc 12 ns 手算表仅作为历史对照保留在 git 历史，不再作为当前交付口径。

数据来源：

- `logs/nanosw_v2final_6_finish.rpt`（v2final OpenSTA `report_checks` / `report_power`，SHA-256 `90d4cb812bdf9bd94771490739b9e539b728880a4e219f302c54a3fc14225354`）
- v2final `6_final.spef`（`/home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/cpu_student_mini_physical_top_asic/v2final/6_final.spef`，SHA-256 `1c9aeabf9ca72f3d5b549559efe547aa81b806005f50f981ef485abd2a531bef`）
- `physical/top_physical_results.json`、`power_activity_results.json`
- v2final 计算结果：`measurements/b1_v2final_summary.json`、`b1_logic_effort_vs_sta_v2final.csv`、`b1_elmore_vs_spef_v2final.csv`、`b1_elmore_spef_raw_v2final.json`、`spef_cap_totals_v2final.json`、`b1_power_alpha_cv2f_data_v2final.csv`、`sky130_cell_caps_v2final.json`
- 复现脚本：`report/scripts/make_b1_v2final_tables.py`

> 不使用 C1 的 +0.148/+0.208 ns，不使用 C1 的 E2/F2/F1 数据。

## B1.1 逻辑努力逐级估算 vs STA（v2final）

- 路径：`data_mem_quad0.0.0.storage → VexRiscv.dBusWishbone_DAT_MISO_regNext[19]$_SDFF_PP1_`（`Path Group: core_clock`，`Path Type: max`，slack **+0.759638 ns**）。
- 方法：对 macro `dout1[19]` 之后的 **11 级**数据路径逐级取：
  - 单元类型 → 近似逻辑努力 `g`、寄生 `p`（buf/clkbuf/inv: g=1,p=1；mux2: g=2,p=2；AOI/OAI 复合门: g=2.5,p=2）；
  - 输入电容 `Cin` 来自 sky130hd liberty `sky130_fd_sc_hd__tt_025C_1v80.lib`（v2final 提取）；
  - 负载 `Cout` 来自 STA 路径的 `Cap` 列；
  - `h = Cout / Cin`，`f = g·h`，`d_model = τ(p + f)`；
  - τ 用本路径 STA 单元延时总和 **3.84 ns** 校准（由 `3.84 / Σ(p+f)` 得 **0.00717 ns**），再逐级比较。
- 逐级结果文件：`measurements/b1_logic_effort_vs_sta_v2final.csv`。
- 汇总：
  - STA 11 级单元延时合计：**3.84 ns**
  - STA macro 输出到端点数据路径总延时：**4.73 ns**（其中连线延时 **0.88 ns**）
  - 手算逐级总延时（校准后）：**3.84 ns**；未包含 0.88 ns 连线延时，整体路径低估约 **18.8%**
  - 逐级误差明显：`net16026` 对应的 buf_4 级手算显著偏大（把大连线电容当作门负载），AOI/OAI/高输入摆率级手算偏小（逻辑努力未建模 slew）；详见 CSV 的 `err_pct` 列。

## B1.2 长连线 Elmore vs SPEF 抽取延时（v2final）

方法：对同一关键路径上的数据网络，在 v2final `6_final.spef` 中取 `*D_NET` 的总电容 `C_total` 与 `*RES` 电阻之和 `R_total`，按分布 RC 近似：

```text
Elmore ≈ R_total * C_total / 2
```

再与 STA 路径中“驱动输出时刻 → 下一级输入到达时刻”的净连线延时逐网比较。结果：`measurements/b1_elmore_vs_spef_v2final.csv`（原始抽取：`b1_elmore_spef_raw_v2final.json`）。

v2final 关键路径摘要：

| net | C_total (pF) | R_total (Ω) | R*C/2 (ns) | STA net delay (ns) | 误差 |
|---|---:|---:|---:|---:|---:|
| net16026 | 0.442586 | 2922.081 | 0.6466 | 0.64 | +1.0% |
| net19678 | 0.302346 | 1507.922 | 0.2280 | 0.18 | +26.6% |
| _14709_ | 0.209977 | 315.856 | 0.0332 | 0.04 | -17.1% |
| _19862_ | 0.0647903 | 417.489 | 0.0135 | 0.02 | -32.4% |

全路径汇总（4 条非零 STA 连线延时网）：

- v2final top：Elmore 合计 **0.9213 ns** vs STA 连线延时合计 **0.88 ns**（**+4.7%**）
- 其余 7 条网 STA 连线延时为 0.00 ns（小 RC 四舍五入），未纳入误差百分比。
- 偏差原因：`R*C/2` 假设均匀分布 RC，实际 SPEF 每网有多个分段（如 net16026 有 34 个电阻段、net19678 有 14 个），且 STA 还包含输入 slew/负载整形；小 RC 网被报告四舍五入到 0.00/0.01 ns。

## B1.3 αCV²f 功耗手算 vs 功耗报告（v2final）

数据来自 `power_activity_results.json`（v2final）与 `logs/nanosw_v2final_6_finish.rpt` 的 `report_power`：

- 功耗角：sky130hd tt, 25 °C, 1.8 V, 100 MHz（`corner`、`frequency_hz`）。
- v2final `6_final.spef` 全部网络电容总和（`*D_NET` 求和）：**1117.7148 pF**（**59202** nets；见 `spef_cap_totals_v2final.json`）。
- P1 seed1 窗口（v2final）：`rtl_cycles_counter=12958`，`total_toggles=132,901,647`，`total_pins=417,768`
  - 平均翻转率 α = total_toggles / (total_pins × cycles) = **0.02455 toggles/pin/cycle**
- αCV²f 手算（只按 SPEF 线电容、平均翻转率）：

```text
P = α C V² f
  = 0.02455 × 1117.7148e-12 F × (1.8 V)² × 100e6 Hz
  = 8.891 mW
```

- 功耗报告（v2final 10 ns top，去掉无表征 Macro internal 组）：
  - 动态总 = Sequential 76.8 mW + Combinational 6.54 mW + Clock 85.1 mW = **168.44 mW**
  - 其中 switching = 0.815 + 4.33 + 37.7 = **42.84 mW**
  - 手算 8.891 mW 约为 switching 的 **20.75%**
- 原因：αCV²f 用平均 toggles/pin 掩盖了始终翻转的时钟网络（Clock 占 85.1 mW，其中 switching 37.7 mW），且 SPEF `PIN_CAP NONE` 不含单元内部功耗/引脚电容；Sequential internal 76.0 mW 为主要内部功耗，不能由线电容 αCV²f 估算。
- 工作负载总功耗对比（P1 seed1）：`total_mw = 180.443 mW = top_mw 171.127 + rom_banks_mw 9.316`；vectorless top 动态 168.44 mW，top 差约 +1.6%（用于报告区分 vectorless 与 workload 两种口径）。

结果文件：`measurements/b1_power_alpha_cv2f_data_v2final.csv`。

## B1.4 解释偏差（数据支持 · v2final）

| 偏差 | 数值 | 原因与数据 |
|---|---:|---|
| 逻辑努力模型 vs v2final 数据路径总延时 | 手算 3.84 ns vs STA 4.73 ns，低估 **18.8%** | 手算按单元延时之和校准，未计连线；STA 连线延时 0.88 ns，其中 net16026 单网 0.64 ns（SPEF R=2922.081 Ω, C=0.442586 pF） |
| Elmore vs v2final STA 连线延时 | 0.9213 vs 0.88 ns，偏高 **+4.7%** | `R*C/2` 均匀分布假设；net19678 +26.6% 因多段 RC（14 个电阻段） |
| αCV²f 线电容手算 vs 报告 switching | 8.891 vs 42.84 mW，仅 **20.75%** | Clock switching 37.7 mW 未被平均翻转率计入；Sequential internal 76.0 mW 不在 αCV²f 线电容项内 |
| vectorless top vs workload top | 168.44 vs 171.13 mW，差 **+1.6%** | 活动窗口不同（uniform vs 真实 SAIF），量级吻合 |

## 历史附录

旧 v1canonical 10 ns top / fullsoc 12 ns 的旧版 B1 草稿、`b1_logic_effort_vs_sta.csv`、`b1_elmore_vs_spef.csv`、`b1_power_alpha_cv2f_data.csv` 与 `b1_elmore_spef_raw.json` 保留在 git 历史中，只作历史对照；当前评分与报告主文以 v2final 的 `_v2final` 文件和本节数值为准。
