# candidate_nano_sw 证据对应表（v2final 最终状态）

> **最终状态（2026-12-18 v2final）**：release `PROMOTE`，全部 gates true；RTL/Nano12/boundary、routed-gate weather 1000 records + q00..q11 12/12 sessions、D.3 v2 五变体消融、D.5 30-window v2final 功耗、top/25 bank 物理签核与 GDS 全部 PASS。旧 v1canonical / 旧 1 MHz boundary-10 / 旧 HOLD 记录仅在 `CORRECTION.md`、`STATUS_ADDENDUM.md` 中作为历史过程保留，不得当作当前状态。
> **状态口径说明**：根目录 `release.json` / `report.html` 是 baseline 工作包（`PARTIAL_NOT_RELEASED`），不是本候选；候选交付状态以 `candidate_nano_sw/release-entry.json` 的 `PROMOTE` 为准。根 `verify_release.py` 校验 baseline 包（`problem_count=0`），不校验候选 PROMOTE 状态。
> 本报告不使用 Desktop `report.html` 的 C1 数据。

| 清单项 | 最终状态 | 主要证据路径 | 备注 |
|---|---|---|---|
| A1.1 数据类型 | 有 | `SPEC.json`；`vpath/`；`a2_four_place_summary.json` | INT8→INT32→Q5.11/Q1.15/BF16-RNE；候选只改固件/ROM，核心与数值合同未改 |
| A1.2 数值范围 | 有 | `a1_cpu_case_coverage.json`；`cpu_records_candidate.jsonl` | 1000/1000 PASS；覆盖 scale-inf/nan/0、饱和、bad-split、bad-expert 等 |
| A1.3 舍入与饱和 | 有 | `SPEC.json`；`a1_cpu_case_coverage.json`；`vpath/` | 13–24 题含 RNE 四种半值情况与 saturate min/max；对 golden 0 mismatch |
| A1.4 版本绑定 | 有 | `version_binding.json`；`VERSION_BINDING.md`；`firmware_version_binding.md` | 硬件/BIOS/SPEC/golden/Nano/model_card/工具链版本与 SHA 均列出 |
| A2 算子算对（CPU 四格） | **PASS** | `measurements/a2_four_place_summary.json`；`cpu_records_candidate.jsonl`；`cpu_records_baseline_routed.jsonl`；`cpu_records_candidate_routed.jsonl` | 四格各 1000/1000、0 payload mismatch；coverage 100% |
| A2.4 协议与恢复（90 条四处） | **PASS** | `measurements/a24_cpu_protocol_qualification.json`；`logs/cpu_protocol_a24/` | MINI-31/32/33 各 30 条：baseline RTL / candidate RTL / baseline routed / candidate routed 各 90/90；events/status/stability/reset-recovery 全通过；routed 全部 90+90 条门级逐周期 exact replay（baseline 113,398,818 cycles / candidate 119,741,238 cycles，0 mismatch/0 races） |
| A3.1 12 道冻结题 | PASS | `nano12/result.json`；`nano12/q00..q11-console.log` | 12/12 token-exact |
| A3.2 开放问题 | 失败（如实披露） | `measurements/a3_sqrt5_open_question_rtl.json`；`logs/open_q_sqrt5_v2_rtl_console.log`；`measurements/a3_nano_interpretation.md`；`sources/experiments/p3-opt/nano_sqrt_results.json`（host reference） | v2 RTL 实测：prompt_tokens=8，status=0 count=11，tokens `67,69,84,97,90,56,71,51,82,8,4`（天气模板“我无法获知实时天气”），答非所问，0/1；1000 条 CPU records payload 0 mismatch |
| A3.3 不编造 | PASS（原始 RTL 日志 + host reference） | `measurements/a3_sqrt5_open_question_rtl.json`；`logs/open_q_sqrt5_v2_rtl_console.log`；`measurements/a3_nano_interpretation.md` | 回答原文为天气模板拒答，不构成编造具体天气/事实；RTL 输出与 host reference tokens 一致 |
| A3.4 讲清原因 | PASS | `measurements/a3_nano_interpretation.md` | 用 11,344 参数、hidden=16、vocab=256、context=32 解释 |
| A3.5 真实执行 | **PASS** | `nano12/result.json`；`fullsoc/nanosw10_uarthack_verilator_summary.json`；`fullsoc/nanosw10_uarthack_nano12_routed_summary.json` | RTL 12/12 + v2final routed 12/12 sessions、12,000 records、0 mismatch、tokens exact |
| A4.1 环境与命令 | 有（一键复现） | `report/one_click_reproduce_cpu.sh`；`report/ONE_CLICK_REPRO.md`；`Dockerfile`；`report/repro_assets/ASSETS.json`；`reproduce_candidate_nano_sw.sh`；`verify_all.py`；`verify_candidate_numbers.py`；`report/logs/one_click_repro.log`；`report/logs/reproduce_latest_cleanroom_full_20261220.log` | 44/44 PASS；一键脚本从安装最小工具到校验证据 + 重编 C.1 host 实验 + 重放 v2 RTL q06 1000 records+Nano（与打包 console 逐字节一致）；`--with-sqrt5` 复现 A3 √5；2026-12-20 干净仓库快照+全新 HOME 环境完整链 `reproduce_latest.sh --full` 一次通过 CPU 44/44 + GPU official 1/9–9/9 + 83/83（日志 1,187,465 bytes）；完整 EDA 物理重建入口另列 |
| A4.2 种子与输入 | 有 | `measurements/a4_input_seed_manifest.json`；`cpu_records_candidate.jsonl`；`nano12/result.json`；`measurements/d3_ablation_results_v2.json` | 1000 题 seeds 1..10/input SHA 对齐；D.3 五变体 q06 输入镜像 SHA `94d74347…` + seeds 1..10；Nano 12 会话 `input_image_sha256`，seed=null 且注明 training_seed=1/确定性推理 |
| A4.3 原始证据 | 有（主要结论均可追溯） | `evidence_index.json`；`logs/`；`logs/open_q_sqrt5_v2_rtl_console.log`；`logs/v2final_gds_top.log`；`fullsoc/nano12_routed_v2final/`；`power_activity_results.json`；`physical/*.json` | 主要结论有原始记录/日志；√5 v2 RTL 原始日志已补；v2final GDS merge 原始日志 `logs/v2final_gds_top.log`（SHA `68da4a9f…` = release merge_log_sha256）随包；routed 12 会话原始 console 随包 |
| B1 模型与仿真对照 | **v2final 当前对象** | `measurements/b1_handcalc.md`；`b1_v2final_summary.json`；`b1_logic_effort_vs_sta_v2final.csv`；`b1_elmore_vs_spef_v2final.csv`；`b1_power_alpha_cv2f_data_v2final.csv`；`logs/nanosw_v2final_6_finish.rpt` | v2final 10ns：11 级逻辑努力 3.84 vs 4.73 ns（-18.8%）；Elmore 0.9213 vs 0.88 ns（+4.7%）；αCV²f 8.891 vs 42.84 mW（20.75%）；SPEF 59202 nets / 1117.7148 pF；动态 168.44 mW |
| B2.1 先预测 | 补充新实验 | `measurements/b2_prediction_new_experiment.md`；`b2_v2_preregistration.md`；`c2_experiments/c2_preregistration.md`；`measurements/b2_chronology_and_provenance.md` | 原主改动历史预测缺失，不编造；两个真正先预测后实测的预注册实验（另有 C.2 单因素预注册作为可核对先预测证据；仅面向未来重验的主指标记录 `measurements/primary_metric_prospective_20261220.md`，不倒填） |
| B2.2 再验证 | 有 | `measurements/b2_prediction_new_experiment.md`；`b2_v2_prediction_results.md` | 预测-实测并列表、偏差百分比与交互解释 |
| B2.3 讲取舍 | 有（已补最终数据） | `measurements/b2_tradeoffs.md` | 比较 candidate / candidate_cfu / candidate_nano_sw / nano-gain；candidate_nano_sw 已更新为 v2final |
| B3.1 时序方程 | **v2final 当前对象** | `measurements/b3_timing_equations.md`；`logs/nanosw_v2final_6_finish.rpt` | setup `12.94 − 12.18 = +0.76 ns`（+0.759638）；hold `3.14 − 2.89 = +0.25 ns`（+0.254039）；与 v2final 报告一致 |
| B3.2 测试条件 | 有 | `report_sections_b3_c.md`；`power_activity_results.json`；`physical/top_physical_results.json` | sky130hd tt / 25°C / 1.8V / 100 MHz 10ns；fullsoc 12ns 单独标注 |
| B3.3 正确性论证 | 有 | `report_sections_b3_c.md`；`data/golden/vectors.jsonl`；`nano12/result.json` | golden 来源与逐位比较方法写明；各阶段 0 mismatch |
| B4.1 一图一论点 | 有 | `report_sections_b3_c.md`；最终报告 | 每张/每表单一论点 |
| B4.2 口径不混 | 有 | `report_sections_b3_c.md`；最终报告 | 硬件周期/墙钟、10ns/12ns、RTL/routed 分开；routed raw cycles 明确 latency-changed |
| B4.3 来源与未完成 | 有 | `report_sections_b3_c.md`；最终报告 §7；`README.md` | 引用、改动、未完成项列出；旧状态仅历史 |
| C.1 原理 | 有（含预注册 host 格式/配置对照） | `report_sections_b3_c.md`；`SPEC.json`；`vpath/*.c`；`measurements/c1_experiments/c1_experiment_summary.md`；`c1_experiment_results.json`；`c1_preregistration_round2.md` | 三算子、定点格式、CPU/GPU 差异、16×16/ROM 容量边界；host-only 实测：配置越界返回对应 BAD_* 状态；BF16 RNE→截断改变 543/1000 条记录、3248 个输出值；Q5.11/Q22 变体 0 变化；预注册 BF16 half-up 5 条 tie 单元测试全中，但定量预测（期望 0.094 个值）被交付集 592 个输出/196 条记录证伪，原因与适用范围已写清 |
| C.2 瓶颈 | 有（含预注册 RTL 预测验证） | `report_sections_b3_c.md`；`results.json`；`physical/top_physical_results.json`；`measurements/c2_experiments/c2_preregistration.md`（提交 `8a398d8`）；`c2_experiment_results.json`；`c2_experiment_summary.md`；`logs/c2_fused_u2_console.log` | P3 占总降幅约 82.9%、访存流量与关键路径；预注册改动 P3 fused-u2：P3 指令 −11.29%、cycles 45,167→41,517（−8.08%）命中瓶颈模型；P1/P2 布局 −3.13%/−4.53%、Nano +0.086% 偏差已数据解释；1000/1000 payload、11/11 tokens 一致 |
| C.3 实验设计 | 有 | `report_sections_b3_c.md`；`nano-gain/README.md`；`d3_ablation_results_v2.json`；`routed_gate_cycle_comparison.json` | 同输入/seed/时钟；五变体+2×2 消融；负结果；测量边界与周期口径披露 |
| C.4 反思与迁移 | 有 | `report_sections_b3_c.md`；`measurements/b1_handcalc.md` | 手算失效点有数据；3 条可验证迁移预测 |
| D.1 算子变快 | PASS | `results.json`、`cpu_records_candidate.jsonl`、`measurements/d1_cpu_per_case_summary.json` | 清单 D.1 逐题比值几何平均 **1.2769×（+27.69%）**；三算子均值比几何平均 1.2851×（+28.51%）为辅助口径；RTL 1000 题无变慢 |
| D.2 有效晋升 | **PASS** | `release-entry.json`；`promotion.json`；`a2_four_place_summary.json`；`top_physical_results.json`；`bank_physical_results.json`；`routed_gate_cycle_comparison.json` | 四格 PASS + v2final 签核 PASS + PROMOTE；同条件 100 MHz；RTL 逐题几何 1.2769×（辅助口径三算子均值比 1.2851×）；routed raw cycle 整体几何 1.1858×（P1/P2/P3 1.0386/1.0268/1.5703×，latency-changed 仅披露）；签核 setup +0.759638 / hold +0.254039 / DRC 0 / antenna 0 |
| D.3 说清原因 | PASS | `measurements/d3_ablation.md`；`d3_ablation_results_v2.json`；`report/logs/ablation_v2_*` | 五变体 v2 全部 1000/1000、11/11 tokens；对照支持因果 |
| D.4 小模型变快 | PASS | `results.json`；`nano12/result.json`；`measurements/b2_chronology_and_provenance.md`；`measurements/primary_metric_prospective_20261220.md` | P3 full session E2E −24.25%；三个时间均列出；原主改动无独立事前主指标文件已披露，2026-12-20 新增仅面向未来重验的提前选定记录（不倒填） |
| D.5 代价报全 | PASS | `results.json`；`d5_canonical_nanosw_top.json`；`power_activity_results.json`；`measurements/routed_gate_cycle_comparison.json` | 面积/功耗/能量/流量齐全；RTL 无变慢；routed 330/1000 变慢（21 条 >5%，最大 +9.15%）已披露且为 latency-changed |

## 已确认的关键数字（v2final）

- top：setup +0.759638 ns，hold +0.254039 ns，Fmax 108.22 MHz，DRC 0，antenna 0，PSM clean；GDS 400,808,406 bytes SHA `b1597800...`；netlist SHA `bf20c2f4...`
- 25 banks：DRC 0 / antenna 0，min setup +1.861 ns / min hold +3.129 ns；12,800 words sweep 0 mismatch
- RTL：1000/1000 records（12 sessions，12,000 checks，0 mismatch），12/12 Nano token-exact
- 清单 D.1 逐题比值几何平均：**1.2769×（+27.69%）**；三算子均值比几何平均 1.2851×（P1 1.1101× / P2 1.1125× / P3 1.7185×）为辅助口径
- Nano：12,581,881 → 9,530,424 cycles（−24.25%）
- v2final routed gate：weather 1000/1000 records、11/11 tokens；q00..q11 12/12 sessions、12,000 records、0 mismatch、tokens exact
- D.5 v2final：P1/P2/P3 184.662 / 186.218 / 177.363 mW；能量 23.23 / 23.46 / 58.80 uJ；annotation min 98.6267%
- routed raw cycle 披露（非性能口径）：330/1000 条高于 baseline routed，21 条 >5%，最大 P1-MINI-25 +9.15%；整体几何 1.1858×，但 `performance_eligible=false`

## CPU 评分总表

- `CPU_SCORECARD.md`：逐检查点对照表，当前 CPU 口径自评 **84/85**（A 34/35、B 20/20、C 20/20、D-CPU 10/10）。

## 最终 release

- `release-entry.json`：`status=PROMOTE`，全部 gates true，`promote=true`
- `results.json`：CPU platform score 10/10
- `promotion.json`：PROMOTE，父链 baseline cpu/p3 未变
- `physical/bank_functional_sweep.json`、`physical/gds_manifest.json`、`physical/gds_bankframes_audit.json`、`firmware_workaround/v2final_physical_closure.json` 全部绑定 v2final
