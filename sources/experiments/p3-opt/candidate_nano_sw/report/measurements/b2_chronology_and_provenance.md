# B2.1 / D.4 预测与主指标时间线及来源披露（CPU，2026-12-20）

本文件用于加固 B2.1 / D.4 的过程证据，**不补造、不倒填任何历史时间戳**。

## 1. 原主改动的真实情况

- `candidate_nano_sw` 的原始主改动（P3 scalar 融合/特化、Nano expert 源码与编译选项、v2 ROM/top 物理重做）在仓库历史和现有文件中**没有**找到改动前带时间戳的预测记录。
- 按评分清单 B2.1 的规则，不事后编造原主改动预测；对外说明一律以"原主改动历史预测缺失"为准。
- 本仓库中**可独立核对、发布时间早于对应实测提交**的预注册证据只有以下两项补充实验（另有 C.2 单因素预注册），它们用于补强"先预测、再验证"的过程证据，不能冒充原主改动的事前预测。

## 2. 可独立核对的时间戳（git 首次提交时间）

以 `git log --diff-filter=A --format='%h %aI %s' -- <path>` 在仓库中核对：

| 实验/文件 | 首次提交 | 作者时间 (+08:00) | 对应实测文件首次提交 | 结论 |
|---|---|---|---|---|
| 补充实验 2：v2 BIOS 消融/功耗预测<br>`report/measurements/b2_v2_preregistration.md`（SHA-256 `b0a02d55edcebbc8aee9394f8ecfa0a6a57c6b8367e13f3245f368942a055cb0`） | `3afbbf41` | 2026-12-17 09:09:38 | `report/measurements/d3_ablation_results_v2.json`：`bb089dd8` 2026-12-17 11:07:07 | 预测提交早于实测提交 1h57m；`d3_ablation_results_v2.json.preregistration_sha256` 与本文件 SHA-256 一致 |
| 补充实验 C.2：P3 fused-u2 瓶颈预测<br>`report/measurements/c2_experiments/c2_preregistration.md`（SHA-256 `e2d7bc46aaf7f6a714fdabbd6e8299ddf7e8d11db36531f0284dba73aa7af0fa`） | `8a398d87` | 2026-12-18 12:28:49 | `report/measurements/c2_experiments/c2_experiment_results.json`：`4f4befac` 2026-12-18 12:32:39 | 预测提交早于结果提交 3m50s；结果 JSON 的 `preregistration.sha256` 与本文件一致 |
| 补充实验 1：`baseline_flags_on` 预测<br>`report/measurements/b2_prediction_new_experiment.md` | `bb089dd8` | 2026-12-17 11:07:07 | 同提交随附实测结果 | 文件内写有预测记录时间 2026-12-16 23:50:57，但该文件首次进入 git 时已含实测数据，**不能独立证明**文件级先预测；仅作为文本过程记录，不作为唯一依据 |

结论：B2.1 的两分证据以补充实验 2 / C.2 的 git 先提交预注册为主（有算式、预计数值、预测原件 SHA-256 与后置实测提交），原主改动缺失如实披露、不补造。

## 3. D.4 小模型主指标选择

- 候选主要改 P3，按清单规则主指标取 **P3 完整会话时间（P3 full session E2E）**；同时报告 P1 首个 token、P2 每 token 与 P3 完整会话三个时间。
- `results.json`、`c2` 结果与 `report/candidate_nano_sw_report.md` §2.3 均列出三个时间；原始证据见 `nano12/result.json`、`fullsoc/nanosw10_uarthack_verilator_summary.json`。
- 原始主改动同样没有独立的主指标预选文件；本文件不补造、不倒填，只明确上述选择口径与现有实测出处。后续任何重跑/新候选必须在构建前提交新的指标选定记录（见 `verify_preregistration_chronology.py` 检查）。
- **2026-12-20 新增的仅面向未来重验的提前记录**：`measurements/primary_metric_prospective_20261220.md`，明确对 2026-12-20 之后的任何 CPU Nano 重建/重验固定主指标为 P3 完整会话时间并要求同时报告三个时间；该文件不倒填 2026-12-16 原始构建，原始缺失继续按本节披露。
- **B2.1 计分证据说明**：本文件 §1–§2 所核验的两项补充实验（`b2_v2_preregistration.md`、`c2_experiments/c2_preregistration.md`）均有“实测前提交的算式与预计数值 + 随后实测结果 + 偏差解释”，作为报告 B2.1/B2.2 的实际先预测证据；原主改动历史预测缺失只作为披露，不冒充历史记录。
