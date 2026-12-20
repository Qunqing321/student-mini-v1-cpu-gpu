# [HISTORICAL v1-BIOS 说明] B2.1 / B2.2 预测记录与补充实验检查结果

> **HISTORICAL（v1-BIOS 数值，不计入当前 v2final 评分证据）**：第 1 个补充实验（`baseline_flags_on`）的实测数字为 v1-BIOS 历史值（P1 19,845.60 / P2 33,804.77 / P3 89,352.40 / Nano 10,911,211）；当前 v2final 以 `d3_ablation_results_v2.json` 的 v2 值（P1 19,844.40 / P2 33,804.68 / P3 89,366.72 / Nano 10,911,729）和第 2 个预注册实验（`b2_v2_prediction_results.md`）为准。第 1 个实验的 v1 数值仅作为预注册先预测后实测的历史过程证据保留。

## 原主改动的历史预测（仍缺失，不编造）

- 在现有 `candidate_nano_sw` 目录和 git 历史中**没有发现**原主改动之前带日期/版本的预测算式与预计数值。
- 按清单规则不事后编造，不把事后结果伪装成原始预测；原主改动 B2.1 的原始历史记录仍如实记为缺失。
- 若之后找到作者原始笔记/提交记录，可把原文、日期、版本、算式和预计值补入本文件。

## 已补充的两个真正“先预测、再验证”实验

1. **实验 1（2026-12-16 23:50:57 预测）：`baseline_flags_on`**
   - 预测文件：`b2_prediction_new_experiment.md`；预测时间早于构建日志（23:51:08 开始）和回放日志（23:58）。
   - 预测 P1≈24,916.8 / P2≈41,284.5 / P3≈64,493.3 / Nano≈9,054,600 cycles。
   - 实测（v1 BIOS）P1 19,845.60 / P2 33,804.77 / P3 89,352.40 / Nano 10,911,211；误差 −20.4% / −18.1% / +38.5% / +20.5%，证明源码 × flags/布局强交互、可加模型失效。

2. **实验 2（2026-12-17 09:05:46 预测，提交 `3afbbf4`）：`v2_uarthack_ablation_power_residual`**
   - 预测文件：`b2_v2_preregistration.md`；SHA-256 `b0a02d55edcebbc8aee9394f8ecfa0a6a57c6b8367e13f3245f368942a055cb0` 已记录并在回放前提交。
   - 先预测了 v2 BIOS 对 D.3 五个消融变体的定量偏移与 ±2 cycles / ±500 cycles 区间，以及 D.5 30 窗口功耗变化 <0.05% 的预测。
   - v2 D.3 **已重跑完成**：5 变体 1000/1000 records、0 mismatch、11/11 tokens；相对预测误差很小（最大 0.175%），但严格的 ±2 cycles / ±500 cycles 区间在多个变体被证伪（如 `nano_only` P3 +139.27 cycles、`p3_only` Nano -3,487 cycles），说明 BIOS 时序偏移也与源码/flags 布局交互。详见 `b2_v2_prediction_results.md` 与 `d3_ablation_results_v2.json`。
   - D.5 v2final 实测已完成（30/30 窗口、output_mismatches=0，P1/P2/P3 184.662/186.218/177.363 mW）；预测“总功耗变化 <0.05%、能量变化 <0.1%”被证伪，偏差原因与实测对照已写入 `b2_v2_prediction_results.md`（预测部分被证伪，但偏差仍 <5% 晋升上限，能量全部下降）。

## 证据文件

- `b2_prediction_new_experiment.md`（实验 1）
- `b2_v2_preregistration.md`、`report/logs/b2_v2_preregistration.sha256`（实验 2 预测原件）
- `b2_v2_prediction_results.md`、`d3_ablation_results_v2.json/.csv`、`report/logs/ablation_v2_*`（实验 2 实测与日志）
- `comparison` 脚本：`scripts/compare_ablation_correctness.py`（v2 日志可用）
