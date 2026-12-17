# candidate_nano_sw 证据对应表（初始盘点）

> **2026-12-17 v2 firmware rebind**：RTL/Nano12/boundary 证据已全部 rebind 到 v2 UART-IRQ workaround BIOS（`ef145c32...`，12,428 words）；12/12 sessions（1000 records each，0 mismatch）与 1000-record weather 重放通过；v1 transcript 仅作 git 历史。`nano12/result.json`、`results.json`、`version_binding.json`、`gate_1000_results.json`、`cpu_records_candidate.*` 均带 v2 hash/firmware_rebind；详见 `measurements/firmware_version_binding.md` 与 `firmware_workaround/rtl_v2_rebind.json`。D.3 消融日志/D.5 power activity 为 v1-BIOS 历史测量（已披露）。

> **2026-12-15 状态更新（优先于下表旧条目，详见 `STATUS_ADDENDUM.md`）**

> 新 10×10 route 追加证据：`measurements/routed10_b1_handcalc.md`、`measurements/routed10_b3_timing_equations.md`、`measurements/routed10_physical_status.md`、`measurements/routed10_eco_status.md`、`measurements/routed10_spef_stats.json`、`measurements/routed10_elmore_vs_spef.csv`、`measurements/routed10_logic_effort_vs_sta.csv`、`measurements/routed10_power_summary.json`。
> - `gate_1000_results.json` 已改为 `RTL_BOUNDARY_REPLAY_ONLY`（不是 routed gate）；`results.json`/`promotion.json`/`README.md` 已统一为 HOLD、candidate_gate_1000=false、promote=false。
> - 新 10×10 mm routed flopmap top `boundary-10/6_final.v` 的 gate 回放正在后台运行；完成后才有 routed gate 1000 条原始日志。
> - 新 route 独立 STA：setup +344.74 ns、hold 0.00 VIOLATED；`6_report` 失败于 PSM-0069 bank_24/VDD；天线 36,768 pin violations；`6_final.sdc` 未生成；仍非最终签核 PASS。
> - A1.4 版本绑定已补 `version_binding.json` / `VERSION_BINDING.md`；A2 的 candidate 逐题 1000 题记录、A3.5 的 12 会话 routed token 仍缺；B2.1/B2.2 原主改动历史记录缺失，已由 2026-12-16 预注册 `baseline_flags_on` 新实验补充（`measurements/b2_prediction_new_experiment.md`）；A3.2 仍为答非所问；A4.1 仍受外部工具链限制。
> - `verify_all.py` 与 `verify_candidate_numbers.py` 的硬编码盘符路径已改为相对路径，并加入 status/gate 一致性检查。
> - **2026-12-17 根因更正**：旧 fullsoc mapped/routed 失败来自 `full_soc_banked5.v` / `mapped5_merged.v` 的 `sram_wrap` 两处接线错误（`wdata` 截断为低 8 位；SRAM 读地址误用已寄存的 `sram_adr0[9:0]` 多一拍），不是同步 SRAM 宏本质不匹配。两处缺陷在原始 `fullsoc_6_final.v` 中由静态检查确认（`measurements/phase2_root_cause/routed_sram_static_check.json`）；2x2 消融显示各自单独修复仍在 cycle 4150 失配，同时修复后的通用 mapped 网表 `mapped5_fixed.v` 全量 134,101,816 cycles 0 mismatch（mapping-level gate，`is_routed_gate=false`，不是 routed 签核 PASS），证据见 `measurements/phase2_root_cause_sram_mapping.md` / `.json`。规范 10 ns `nanosw` routed gate 回放仍未完成，整体仍 `HOLD` / `candidate_gate_1000=false` / `promote=false`。


状态说明：`有`=文件存在且可核对；`待补`=需要从构建目录或新实验补齐；`FAIL/HOLD`=现有记录明确失败。

| 清单项 | 现状 | 主要证据路径 | 备注 |
|---|---|---|---|
| A1.1 数据类型 | 有 | `SPEC.json`；`sources/experiments/p3-opt/candidate_nano_sw/vpath/` | 数值契约沿用 baseline，未改硬件/ISA |
| A1.2 数值范围 | 有 | `nano12/result.json`；`data/records/cpu.jsonl` | 12 sessions 1000 records 逐项检查 |
| A1.3 舍入与饱和 | 有 | baseline SPEC/源码；candidate vpath | 候选只改固件/ROM，未改数值规则 |
| A1.4 版本绑定 | 部分有 | `results.json`、`physical/*.json`、`data/nano/model-card.json` | 需要整理 CPU 核心/ROM/模型/测试集/工具链版本索引 |
| A2 算子算对（CPU） | 待补门级 | `nano12/result.json` RTL；`release-entry.json` `candidate_gate_1000=false` | 优化后 routed gate FAIL（0 UART），A2 系数当前 ×0.7 |
| A3.1 12 道冻结题 | 有 | `nano12/result.json`、`nano12/qNN-console.log` | 12/12 token-exact |
| A3.2 开放问题 | 有但答非所问 | `nano12/result.json` 或 Nano 会话记录 | √5 回答“我无法获知实时天气”，按清单 0/1（CPU/GPU 各扣 1） |
| A3.3 不编造 | 有 | Nano 回答记录 | 未编造事实；天气模板答非所问另计 |
| A3.4 讲清原因 | 待补报告 | 需写词表/训练域/参数量解释 | 现有 JSON 有 tokens/UNK 位置，需写入报告 |
| A3.5 真实执行 | 有（RTL） | `nano12/result.json`；`power_activity_results.json` | 10 ns top 路由网表有 30-seed 功耗活动窗口，但路由 gate 1000 未通过 |
| A4.1 环境与命令 | 部分有 | `scripts/reproduce_candidate_nano_sw.sh`、`scripts/verify_all.py`、`candidate_nano_sw_report.md` | 校验与重建入口齐全；完整“从装工具到出结果”仍受外部 LiteX/VexRiscv/ORFS/OpenRAM 镜像限制 |
| A4.2 种子与输入 | 有 | `data/records/cpu.jsonl`（input_sha256/seed）；`power_activity_results.json` | 报告中已引 |
| A4.3 原始证据 | 有 | `evidence_index.json`（113 个工作区文件 + 核心 24 文件 + build 路径）；`logs/` | 大文件记录原路径+SHA |
| B1.1 关键路径手算 | 有（初稿） | `measurements/b1_handcalc.md`、`b1_logic_effort_vs_sta.csv`、`logs/nanosw_6_finish.rpt` | 10 ns 最差路径 12 级逻辑努力 vs STA；τ 用单元延时和校准 |
| B1.2 长连线手算 | 有（初稿） | `measurements/b1_elmore_vs_spef.csv`、`b1_elmore_spef_raw.json` | SPEF R*C/2 vs STA 连线延时；10 ns +13.8%，12 ns -17.8% |
| B1.3 功耗手算 | 有（初稿） | `measurements/b1_power_alpha_cv2f_data.csv`、`b1_handcalc.md` | α=0.023126；SPEF 线电容 1120.47 pF；手算 8.40 mW vs switching 43.28 mW / 动态 168.24 mW |
| B1.4 解释偏差 | 有（初稿） | `measurements/b1_handcalc.md` | 偏差%+原因+支持数据已写 |
| B2.1 先预测 | 补充新实验 | `measurements/b2_prediction_new_experiment.md` | 2026-12-16 先写预测再做 `baseline_flags_on`；原主改动历史预测仍缺、不编造 |
| B2.2 再验证 | 有（新实验） | `measurements/b2_prediction_new_experiment.md` | 预测 vs 实测并列表 + 偏差百分比 + 交互模型解释 |
| B2.3 讲取舍 | 有（初稿） | `measurements/b2_tradeoffs.md` | 仓库内真实方案对比，未用 C1 数据 |
| B3.1 时序方程 | 有（初稿） | `measurements/b3_timing_equations.md` | 10 ns +0.290/+0.202；12 ns +0.071/+0.346；已代入真实路径数值 |
| B3.2 测试条件 | 有（初稿） | `report_sections_b3_c.md`；`power_activity_results.json`；`fullsoc_physical_results.json` | 条件表已写清 10 ns/12 ns 区分 |
| B3.3 正确性论证 | 有（初稿） | `report_sections_b3_c.md`；`data/golden/vectors.jsonl`；`nano12/result.json` | 逐位比较与 12,000 检查已写 |
| B4.1 一图一论点 | 有（初稿） | `report_sections_b3_c.md` | 报告组织约定已写 |
| B4.2 口径不混 | 有（初稿） | `report_sections_b3_c.md` | 硬件周期/仿真墙钟、10/12 ns、RTL/gate 分开 |
| B4.3 来源与未完成 | 有（初稿） | `report_sections_b3_c.md`；`README.md`；`CORRECTION.md` | 来源、改动、未完成项已列出 |
| C1 原理 | 有（初稿） | `report_sections_b3_c.md`、`SPEC.json`、`vpath/*.c` | 三算子、定点格式、CPU/GPU 差异与配置边界已写 |
| C2 瓶颈 | 有（初稿） | `report_sections_b3_c.md`、`results.json`、STA 时序报告 | P3 占总周期降幅 82.9%；关键路径为 SRAM→DBus/DFI |
| C3 实验设计 | 有（初稿） | `report_sections_b3_c.md`、`nano-gain/README.md`、`fullsoc_physical_results.json` | 控制变量、负结果对照、测量边界已写 |
| C4 反思与迁移 | 有（初稿） | `report_sections_b3_c.md`、`measurements/b1_handcalc.md` | 手算失效点 + 3 条可验证迁移预测 |
| D.1 算子变快 | 有 | `results.json`：几何平均 1.2851× (+28.51%) | 三大算子分别 1.110×/1.113×/1.718× |
| D.2 有效晋升 | FAIL | `release-entry.json`：`promote=false`、`candidate_gate_1000=false` | routed gate 修通前 0 分 |
| D.3 说清原因 | 有（已跑消融） | `measurements/d3_ablation.md`、`d3_ablation_results.json`、`ablations/*/run_weather/console.log` | full / p3_only / nano_only / flags_off / baseline_flags_on 五组同 harness 实测，1000 records + 11 tokens 均一致 |
| D.4 小模型变快 | 有（RTL） | `results.json`：Nano E2E 12,581,881→9,530,542（−24.25%） | 主指标 P3 full session E2E；10 ns/12 ns 口径需写清 |
| D.5 代价报全 | 有 | `results.json` area/power/traffic/fallback；`power_activity_results.json` | 功耗/面积/流量/无回退均有；工作负载功耗为 routed top 30-seed |

## 已确认的关键数字

- 10 ns top：setup +0.290046 ns，hold +0.202292 ns，DRC 0，antenna 0
- 12 ns fullsoc：setup +0.071342 ns，hold +0.345554 ns，DRC 0，antenna 0，GDS 443,907,878 bytes
- RTL：1000/1000 records（12 sessions，12,000 checks，0 mismatch），12/12 Nano token-exact
- 算子几何平均：1.2851×（P1 1.1101×，P2 1.1125×，P3 1.7185×）
- Nano：baseline 12,581,881 cycles → candidate 9,530,542 cycles（−24.25%）
- Routed gate：FAIL，observed_uart_bytes=0，expected_first_uart_cycle=4150

> - 新增/更新证据：`cpu_records_candidate.jsonl` / `cpu_records_candidate_summary.json`（candidate RTL 1000 题逐题，0 payload mismatch；逐题几何平均 1.2768×）；`measurements/a1_cpu_case_coverage.json`（baseline 1000 题全部 PASS，bit mismatch 0）；`measurements/a3_nano_interpretation.md`（A3.4 解释）；`measurements/routed10_physical_status.md`（新 10×10 route 独立 STA/DRC/天线/PSM 状态）。

## 2026-12-18 v2final 完整物理闭环（最终状态）

- 新签核对象：v2final top netlist `bf20c2f478c4d75166674f5c43c8462cb06cd4bc954da990552443adeed1ac15`，GDS `b1597800ffb1f673c32d2a146df4e53326165c07b7bc1fab73fc3a38f333e63e`；25 个 v2final registered banks（300×300/met4/density 0.25）全部重做。
- 物理：top setup +0.759638 ns / hold +0.254039 ns / Fmax 108.22 MHz / DRC 0 / antenna 0 / PSM clean；banks 25/25 DRC 0、antenna 0、min setup +1.861 ns、min hold +3.129 ns；banks 功能 sweep 12,800 words 0 mismatch。
- 功能：v2final routed-gate weather 1000/1000 records、11/11 tokens；q00..q11 12/12 sessions、12,000 records、0 payload mismatch、tokens exact；A2 四格 PASS。
- D.5：v2final top+bank 30-seed activity power 30-record PASS；P1/P2/P3 184.662/186.218/177.363 mW；annotation min 98.6267%。
- Release：`status=PROMOTE`，全部 gates true，`promote=true`。旧 v1canonical top/bank 证据与旧 legacy bank power 披露被 v2final 完整闭环取代，旧文件只在 git 历史保留。