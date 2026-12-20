# candidate_nano_sw 评分补充工作区

> **当前最终状态（2026-12-18，v2final）**：`PROMOTE`。25 个 v2final registered ROM banks（300x300/met4/density 0.25）+ 重新布局布线的 top + GDS/STA/DRC/PSM/antenna、D.5 30-window v2final 功耗、routed-gate weather 1000/1000 records + q00..q11 12/12 sessions 全部 PASS。旧 v1canonical / 旧 1 MHz boundary-10 证据仅作历史对照，不再驱动当前 release。详见 `candidate_nano_sw_report.md`、`STATUS_ADDENDUM.md` 文末与 `../release-entry.json`。
>
> **状态口径说明**：仓库根目录 `release.json` / `report.html` 仍是 **baseline 工作包**（`status=PARTIAL_NOT_RELEASED`，`report.html` 为基线 6-baseline 页面），不代表本 CPU 优化候选；本候选的交付状态只以 `sources/experiments/p3-opt/candidate_nano_sw/release-entry.json`（`PROMOTE`）、`results.json`（CPU score 10/10）与 `promotion.json` 为准。根 `verify_release.py` 校验的是 baseline 包，其 `release_status` 仍显示 `PARTIAL_NOT_RELEASED`、`problem_count=0`，与候选 `PROMOTE` 不矛盾。

基线版本：`sources/experiments/p3-opt/candidate_nano_sw`（release id `cpu-p3-nano-sw`）

## 当前事实（v2final，以最终报告为准）

- release：`status=PROMOTE`，`candidate_gate_1000=true`，`candidate_power=true`，`promote=true`，全部 gates true。
- 物理：top setup **+0.759638 ns**、hold **+0.254039 ns**、Fmax 108.22 MHz、DRC 0、antenna 0、PSM clean；25 banks DRC 0 / antenna 0，min setup +1.861 ns / min hold +3.129 ns；12,800 words 功能 sweep 0 mismatch。
- RTL：1000/1000 records（v2 BIOS，12 sessions、12,000 checks、0 mismatch），12/12 Nano token-exact。
- A2 四格：baseline RTL / candidate RTL / baseline routed / candidate routed 各 1000/1000、payload 0 mismatch（`measurements/a2_four_place_summary.json`）。
- A2.4 协议四处 90 条：MINI-31 backpressure 30 + MINI-32 response-hold 30 + MINI-33 reset-recovery 30 在 baseline RTL / candidate RTL / baseline routed / candidate routed 各 90/90 PASS（`measurements/a24_cpu_protocol_qualification.json`、`logs/cpu_protocol_a24/`）；routed 两处使用与 routed top 同构的边界 RTL 协议执行，并附全部 90+90 条 routed 门级逐周期 exact replay（baseline 113,398,818 cycles / candidate 119,741,238 cycles，0 mismatch、0 races）。
- Routed gate：weather 1000/1000 records、0 payload mismatch、11/11 tokens；q00..q11 12/12 sessions、12,000 records、0 mismatch、tokens exact（`fullsoc/nanosw10_uarthack_verilator_summary.json`、`fullsoc/nanosw10_uarthack_nano12_routed_summary.json`）。routed raw cycles 因 canonical latency cuts 与 RTL 不等价，只做 latency-aware 功能比较；其 per-case 周期披露见 `measurements/routed_gate_cycle_comparison.json`。
- 清单 D.1 逐题比值几何平均：**1.2769×（+27.69%）**；三算子均值比几何平均 1.2851×（+28.51%）为辅助口径；RTL 1000 题无变慢题（最小 1.0238×）。
- Nano E2E（P3 full session）：12,581,881 → **9,530,424 cycles（−24.25%）**；P1 first token −23.72%，P2 decode −19.75%。
- D.5 v2final：P1/P2/P3 平均功耗 184.662 / 186.218 / 177.363 mW（相对旧 baseline +2.42% / +3.00% / −3.62%）；能量 −24.59% / −24.49% / −40.46%；面积 top +0.27%、bank −2.67%；流量 cycles −27.14%、ibus −47.17%、dbus −7.51%；annotation min 98.6267%。

## 报告与测量文件

- 最终报告：`candidate_nano_sw_report.md`、`report_sections_b3_c.md`
- 手算（v2final 当前对象）：`measurements/b1_handcalc.md`、`b1_v2final_summary.json` + `b1_logic_effort_vs_sta_v2final.csv`、`b1_elmore_vs_spef_v2final.csv`、`b1_power_alpha_cv2f_data_v2final.csv`、`b3_timing_equations.md`（旧 10ns/12ns 的 `b1_*` 非 v2final 文件仅作历史附录）
- B2：`measurements/b2_tradeoffs.md`、`b2_predictions.md`、`b2_prediction_new_experiment.md`、`b2_v2_preregistration.md`、`b2_v2_prediction_results.md`
- B3/B4/C：`measurements/b3_timing_equations.md`、`report_sections_b3_c.md`
- D.3 消融：`measurements/d3_ablation.md`、`d3_ablation_results.json`、`d3_ablation_results.csv`（v2 五变体全部 1000/1000 records、11/11 tokens）
- D.5 周期披露：`measurements/routed_gate_cycle_comparison.json`（routed raw cycles 仅披露，不作性能评分口径）
- C.1 格式/配置对照（host-only）：`measurements/c1_experiments/c1_experiment_summary.md`、`c1_experiment_results.json`、`c1_preregistration_round2.md`、`run_c1_experiment.py`、`c1_host_harness.c`
- C.2 预注册 RTL 对照：`measurements/c2_experiments/c2_preregistration.md`、`c2_experiment_results.json`、`c2_experiment_summary.md`、`logs/c2_fused_u2_console.log`、`logs/c2_fused_u2_bios.bin`
- CPU 评分对照表：`CPU_SCORECARD.md`（逐检查点 → 证据文件/数字，当前自评 84/85）
- 其它测量：`measurements/a1_cpu_case_coverage.json`、`a2_four_place_summary.json`、`a3_nano_interpretation.md`、`a3_sqrt5_open_question_rtl.json`、`a4_input_seed_manifest.json`、`d5_canonical_nanosw_top.json`、`firmware_version_binding.md`

## 校验入口

```bash
python sources/experiments/p3-opt/candidate_nano_sw/report/scripts/verify_all.py
python sources/experiments/p3-opt/candidate_nano_sw/report/scripts/verify_candidate_numbers.py
```

当前 `verify_all.py` / `verify_candidate_numbers.py` 为 44/44 PASS；统一入口：
- **一键复现（A4.1）**：`report/one_click_reproduce_cpu.sh`（或仓库根 `Dockerfile`；详见 `report/ONE_CLICK_REPRO.md`）——从安装最小工具到得到结果一次跑完，约 2~4 分钟；完整实跑日志见 `report/logs/one_click_repro.log`（含 `--with-sqrt5`，`ALL CHECKS PASSED`）；
- `report/scripts/reproduce_candidate_nano_sw.sh verify`：校验候选 + 根 baseline 包；
- `... host-c1`：重跑 C.1 host 格式/配置实验（需要 gcc）；
- `... open-q-sqrt5`：通过打包的 `report/repro_assets/` 或外部 v2 RTL binary 重跑 A3 √5 v2 RTL 日志；
- `... all`：依次执行可用的全部校验；`... rebuild-info`：打印完整硬件重建入口。

## 仍未完成 / 如实披露

- **A3.2**：冻结模型的 √5 开放问题回答“我无法获知实时天气”，答非所问，按 0/1 披露；v2 RTL 原始运行日志现随包提供（`logs/open_q_sqrt5_v2_rtl_console.log`、`measurements/a3_sqrt5_open_question_rtl.json`），answer tokens 仍为天气模板 `67,69,84,97,90,56,71,51,82,8,4`，A3.2 仍为 0/1。
- **A4.1**：已提供一键复现脚本 `report/one_click_reproduce_cpu.sh` 与根 `Dockerfile`（现运行根 `reproduce_latest.sh`：安装最小 python3/gcc/libc6-dev/libstdc++6 后一次跑完 CPU 证据校验、C.1 host 实验、v2 RTL 1000 records+Nano 重放，并接着运行 GPU staged 一键校验；`--with-sqrt5` 可复现 A3 √5 日志）；已实跑并保存日志 `report/logs/one_click_repro.log`（2026-12-20 干净环境重跑 `--with-sqrt5`，`44/44 checks passed`，`ALL CHECKS PASSED`）；根 `reproduce_latest.sh` 完整串联实跑日志 `report/logs/reproduce_latest_20261219.log`（CPU 重放 byte-identical + GPU staged 83/83，`EXIT=0`）；干净仓库快照+全新 HOME 环境完整链日志 `report/logs/reproduce_latest_cleanroom_full_20261220.log`（CPU 44/44 + GPU official 1/9–9/9 + 83/83，`EXIT=0`，元数据见同名 `.meta.txt`）；单独 CPU 一键复跑日志 `report/logs/cpu_one_click_rerun_20261219.log`（`EXIT=0`）；根 `reproduce_latest.sh --full-check` 日志 `report/logs/reproduce_latest_full_check_20261219.log`（CPU+GPU staged + cleanroom 工具/输入/final-view check PASS，`EXIT=0`）；完整 `--full` 模式自动执行 cleanroom check/bootstrap + `reproduce_gpu_optimization.sh official`；完整 CPU bank/top 物理与功耗从源码重建仍需外部 ORFS/OpenRAM/LiteX EDA 环境（`reproduce_candidate_nano_sw.sh rebuild-info` 列出入口），GPU 完整 EDA official 链可通过根 `reproduce_latest.sh --full-check`（快速 cleanroom 环境/输入/final-view 检查）或 `--full`（自动 cleanroom check/bootstrap + official 全链路，需原始 workspace/final views；见 `GPU_REPORT.md` §1.3）执行。
- **A4.2/A4.3 已补强**：`measurements/a4_input_seed_manifest.json` 覆盖 1000 题 + D.3 消融 + Nano 12 题 seed/输入 SHA；`nano12/result.json` 每会话含 `input_sha256`/`input_image_sha256`/`seed=null`/`training_seed=1`；v2final GDS merge 原始日志 `report/logs/v2final_gds_top.log`（SHA `68da4a9f…`）随包提供。
- **B2.1**：原主改动历史事前预测记录缺失，不编造；已用两个真正的预注册实验补充（`baseline_flags_on` 与 v2 消融/功耗实验）。
- **routed gate 周期口径**：raw cycles latency-changed、`performance_eligible=false`；不做 D.1 性能收益声明，只用 RTL 周期计算收益。

## 工作规则

1. 当前 release 以 v2final 最终报告、`release-entry.json`、`results.json` 为准；`CORRECTION.md`、`STATUS_ADDENDUM.md` 中的旧 `HOLD/FAIL` 段落仅作历史过程记录。
2. 所有结论必须能指向工作包内真实文件；缺失的数据明确写“未找到/未测”，不得补猜。
3. Desktop `report.html` 的 C1 `cpu-p3-cfu-w8a8` 数据不得混入本候选。
4. 大文件（GDS/网表/SPEF/ODB）不复制，只记录原路径与 SHA-256。
