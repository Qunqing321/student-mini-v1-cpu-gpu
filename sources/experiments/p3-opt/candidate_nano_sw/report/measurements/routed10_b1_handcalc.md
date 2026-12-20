# 新 10×10 routed top B1 手算与实测对照（2026-12-15）

> **历史归档说明（2026-12-18）**：本文件为 v2final 闭环前的历史过程/中间状态记录，其中的 HOLD / FAIL / in-progress / 待完成 仅为当时状态，不再代表当前交付。当前最终状态为 **PROMOTE**：v2final top/25 bank 物理签核 PASS，routed-gate weather 1000/1000 + q00..q11 12/12 sessions PASS，D.3 v2 五变体 PASS，D.5 v2final 30-window power PASS。最终口径见 `candidate_nano_sw_report.md`、`evidence_map.md`、`../release-entry.json`。


本文件只对应 **10×10 mm flopmap full-SoC routed top**
`boundary-10/6_final.v`（1 MHz，`core_clock = 1000 ns`），不把旧 10 ns CPU top
或旧 12 ns SRAM-macro fullsoc 的数字混入。

数据来源：

- `/home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/cpu_student_mini_physical_top_asic/boundary-10/6_final.v`
- 同一目录的 `6_final.spef`（1.1 GB，464,318 nets）
- `fullsoc-trace-routed10/sta_setup.rpt`、`sta_hold.rpt`
- `fullsoc-trace-routed10/newroute_power.rpt`
- 已整理到本目录的：
  - `routed10_spef_stats.json`
  - `routed10_elmore_stats.json`
  - `routed10_elmore_path.json`
  - `routed10_cell_caps.json`
  - `routed10_power_summary.json`
  - `routed10_logic_effort_vs_sta.csv`
  - `routed10_elmore_vs_spef.csv`
  - `routed10_b1_summary.json`

## B1.1 逻辑努力逐级估算 vs STA

新 route 最差 setup 路径：

```text
boundary_VexRiscv.dBusWishbone_DAT_MOSI[19]$_DFFE_PP_/Q
  -> _1212105_ (nand2_1) -> _1212321_ (o21ai_0)
  -> data_mem_grain14[151][3]$_DFFE_PP_/D
```

从 `sta_setup.rpt`（condensed `full_clock_expanded` 输出）读取的 path 分段增量：

| 段 | 时间增量 | 说明 |
|---|---:|---|
| launch FF `/CLK -> /Q` | 73.19 ns | `edfxtp_1` clk-to-Q（condensed report 单列） |
| `Q -> _1212105_/Y` | 74.10 ns | `boundary...MOSI[19]` net + `nand2_1` cell（合并行） |
| `_1212105_/Y -> _1212321_/Y` | 452.82 ns | `_0898666_` net + `o21ai_0` cell（合并行） |
| `_1212321_/Y -> capture /D` | 35.01 ns | endpoint D 前的 net delay（condensed report 单独打印） |
| **data arrival** | **641.66 ns** | 与 `sta_setup.rpt` 的 `641.66 data arrival time` 一致 |

对两级组合逻辑做近似逻辑努力手算：

- 输入电容 `Cin`：取 sky130hd liberty 中该 cell 的所有 input pin 平均电容；
- 负载 `Cout`：取 SPEF 中该级输出 net 的 `*D_NET` 总电容；
- effort：`h = Cout / Cin`，`f = g * h`，`weight = p + f`；
- 用两级 STA 合并增量之和 `526.92 ns` 校准单一 `τ`（`τ = 0.10466 ns`），
  使手算总延迟与校准对象相等；因此“总延迟匹配”是校准结果，逐级比例才是模型预测。

逐级结果（完整 CSV：`routed10_logic_effort_vs_sta.csv`）：

| 级 | cell | Cin (pF) | Cout net | Cout (pF) | h | g | p | f | 手算 (ns) | STA 合并增量 (ns) | 相对误差 |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | `nand2_1` (`_1212105_`) | 0.0023195 | `_0898666_` | 0.0651248 | 28.077 | 1.5 | 1.5 | 42.116 | 4.565 | 74.10 | **-93.8%** |
| 1 | `o21ai_0` (`_1212321_`) | 0.0017037 | `build_soc_coursesimsoc_data_port_dat_w[115]` | 3.39971 | 1995.525 | 2.5 | 2.0 | 4988.813 | 522.355 | 452.82 | **+15.4%** |

若用上一级 net 的 SPEF 树 Elmore（20.3746 ns）从 74.10 ns 中粗扣，则该级 cell 约
53.73 ns，手算仍偏低约 91.5%；`o21ai_0` 前级 net Elmore 仅 0.00199 ns，基本可忽略，
手算偏高 15.4%。偏差来源是：

1. 逻辑努力没有建模前级大负载/慢输入 slew（`nand2_1` 经 20.37 ns Elmore 的
   `boundary...MOSI[19]` 树进入，input slew 很大）；
2. 逻辑努力没有建模分布式 RC 连线；
3. 该 flopmap 路径只有 2 个组合门，但一级输出 net 挂了 512 个 sink（3.39971 pF），
   单级 `h` 高达 1995.5，远离标准逻辑努力均匀扇出假设。

## B1.2 长连线 Elmore vs SPEF 抽取延时

方法：不直接用 `R_sum * C_total / 2`（该式只对简单均匀链近似，对多分支树会严重高估），
而是从 SPEF 的 `*D_NET` block 取：

- `*RES` 构造 RC 树（driver 为 `*CONN` 中 direction `O` 的节点）；
- 节点电容 `C_node = ground cap + 0.5 * coupling cap`（耦合电容按两端各半接地近似）；
- 自叶向根累计 subtree capacitance `C_sub(e)`；
- `Elmore(sink) = Σ_{e on root→sink} R_e * C_sub(e)`，单位换算为 ns。

路径三个 net 的结果（完整 CSV：`routed10_elmore_vs_spef.csv`）：

| net | sink | total C (pF) | ground C (pF) | coupling C (pF) | R 段数 | ΣR (Ω) | sink 数 | 朴素 RΣ*C/2 (ns) | 树 Elmore (ns) | STA net delay (ns) | Elmore 相对 STA |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `boundary_VexRiscv.dBusWishbone_DAT_MOSI[19]` | `*629378:A` (`_1212105_/A`) | 11.0389 | 6.490272 | 4.548674 | 4758 | 119423.511 | 2054 | 659.152 | **20.374641** | 未单列 | — |
| `_0898666_` | `*629594:B1` (`_1212321_/B1`) | 0.0651248 | 0.030573 | 0.034552 | 13 | 574.491 | 4 | 0.0187 | **0.001993** | 未单列 | — |
| `build_soc_coursesimsoc_data_port_dat_w[115]` | `*773361:D` (`data_mem_grain14[151][3]/D`) | 3.39971 | 1.907495 | 1.492220 | 1281 | 34196.227 | 512 | 58.129 | **20.899222** | **35.01** | **-40.3%** |

路径 Elmore 合计：**20.374641 + 0.001993 + 20.899222 = 41.275856 ns**。

说明：

- 当前 `sta_setup.rpt` 是 condensed path report：endpoint `.../D` 的 35.01 ns 是单独
  可见的 net delay；中间 input pin 的 net row 没有单独打印，因此 `MOSI[19]` 和
  `_0898666_` 的 STA 单项 net delay 留空，不编造。
- 对 `dat_w[115]`，树 Elmore 20.90 ns 比 STA endpoint net delay 35.01 ns 低 40.3%：
  半耦合接地假设忽略了 Miller 效应/攻击线翻转，且 STA 使用分布式 RC/波形整形而非
  单一 Elmore 标量。
- 朴素 `R_sum*C_total/2` 对 `MOSI[19]` 给出 659.15 ns，而实际树 Elmore 只有
  20.37 ns（高估约 32.4 倍），原因是 `R_sum` 是所有分支电阻之和而非根到 sink 路径
  的串联电阻；对高扇出树必须按树计算。
- hold 路径 net `boundary_VexRiscv.dataCache_1._zz_ways_0_datasymbol_read[1]`
  SPEF 总电容 0.0021435 pF、1 段 46.902 Ω，树 Elmore 仅 **0.0000503 ns**，
  与 `sta_hold.rpt` 中 launch FF `/Q` 到 capture `/D` 约 0.00 ns 的增量一致。

## B1.3 αCV²f 功耗手算 vs 功耗报告

新 route 目前只有 OpenROAD `report_power` 的 **vectorless** 报告
（`newroute_power.rpt`，1 MHz，sky130hd tt 25 °C，1.8 V）：

| 组 | 功耗 (mW) | 占比 |
|---|---:|---:|
| Sequential | 9.99 | 54.9% |
| Clock | 8.08 | 44.4% |
| Combinational | 0.123 | 0.7% |
| Macro | 0.00 | 0.0% |
| **Total** | **18.2** | **100%** |

SPEF 全设计 `*D_NET` 电容求和：

- nets = **464,318**
- total cap = **14,093.621947 pF**
- max net cap = 11.5483 pF（`boundary_VexRiscv.dBusWishbone_DAT_MOSI[17]`）

用 αCV²f 对总电容做量级/敏感性检查（V=1.8 V，f=1 MHz）：

```text
C * V² * f = 14,093.621947e-12 F × (1.8 V)² × 1e6 Hz
           = 45.6633 mW
P(α) = α × 45.6633 mW
```

- 若假设全设计统一有效翻转率 α，则报告 total 18.2 mW 对应 α_eff ≈ **0.3986**；
- 这只是用总电容反推的等效值，不代表真实 workload 活动率；
- 报告 Clock 单独占 8.08 mW（44.4%），说明用单一平均 α 无法解释时钟网络的
  高翻转率；
- 新 route 尚未生成 30-seed workload SAIF；旧报告中的
  `α = 0.023126`、`178.014 mW`、`100 MHz` 属于旧 10 ns CPU top，不能写成新
  route 的实测功耗。
- 结果文件：`routed10_power_summary.json`。

## B1.4 偏差汇总（新 route 数据）

| 偏差项 | 数值 | 原因与数据支持 |
|---|---|---|
| 逻辑努力 vs STA `nand2_1` 合并段 | 手算 4.565 ns vs STA 74.10 ns（**-93.8%**） | 前级 `MOSI[19]` 是 2054-sink、11.04 pF 的未缓冲树（Elmore 20.37 ns），慢 slew 使 cell delay 远超逻辑努力估计；无连线项 |
| 逻辑努力 vs STA `o21ai_0` 合并段 | 手算 522.355 ns vs STA 452.82 ns（**+15.4%**） | 输出 net 挂 512 sinks、3.39971 pF，单级 h≈1995；Calibrated τ 与逻辑努力未准确反映 slew/大负载非线性 |
| 树 Elmore vs STA `dat_w[115]` net | 20.899 ns vs 35.01 ns（**-40.3%**） | 半耦合接地近似忽略 Miller/攻击线；STA 为分布式 RC/波形模型；小 net 报告取整也有限 |
| 朴素 RΣ*C/2 vs 树 Elmore (`MOSI[19]`) | 659.152 ns vs 20.375 ns（**+32.4×**） | 多分支树中 ΣR 不是路径串联电阻；必须做树遍历 |
| 全电容 αCV²f vs vectorless 报告 total | 45.663 mW·α；18.2 mW 反推 α≈0.399 | vectorless 非 workload SAIF；clock 占 44.4%，单一 α 不能解释内部/时钟功耗；不能与旧 100 MHz 178 mW 混用 |

结论：新 routed top 的设计特点（flopmap、无 buffer 树的超大扇出）让简单逻辑努力/
Elmore 偏差比旧 10 ns 宏设计更极端；这组手算已能解释为什么 1 MHz 下 setup 仍有
+344.74 ns 余量，但 hold/antenna/PSM/`6_final.sdc` 仍未完成签核。
