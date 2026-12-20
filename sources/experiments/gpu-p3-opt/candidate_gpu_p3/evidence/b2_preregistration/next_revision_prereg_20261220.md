# GPU Nano 下一次修订（docs/evidence-only）复验预注册（2026-12-20）

- 状态：`PREREGISTERED_AWAITING_REVALIDATION`（尚未运行复验，不声称已有新实测）。
- 基准提交：`53dfbab913d253853584e0816e3585730d799665`。
- 改动范围：仅文档/证据清理（GPU 报告路径与乱码修复、B3.1 方程显示修正、预注册与时间线记录）。GPU `source/`、defines、冻结输入与 official latency-2 最终视图均未改动。

## 不得倒填的历史披露

本文件是 2026-12-20 新建的前瞻记录，**不改变** 2026-12-15 主改动缺少独立动手前预测/主指标文件的历史事实，也不得被解释为当年的预注册。原披露见 `B2_PREDICTION_CHRONOLOGY.md` 与 `D4_PRIMARY_METRIC.md`。首次提交时间由 git 记录。

## 主指标与三个时间（预测）

候选主要改 P3，主指标固定为 **P3 完整会话时间**（`full_session_cycles`，RTL/门级硬件周期，不用墙钟或 SimX 功能模拟器周期替代）。同一输入、同一构建、同一计数口径下还需报告：P1 首个 token 时间、P2 每个 token 时间、P3 整次会话时间。

预测依据：本修订不改动 device 源码/defines/输入/最终视图，因此确定性 RTL/门级周期应等于当前冻结实测值。

算式：

```text
q00 candidate_full_session_cycles(revision) = 4,754,659 * (1 + 0) = 4,754,659 cycles
q00 baseline_full_session_cycles(revision)  = 6,671,159 cycles
expected speedup = 6,671,159 / 4,754,659 = 1.4031x (+40.31%)
12-question RTL total = 95,244,669 cycles (baseline 132,751,799; geo speedup 1.396825x, +39.68%)
post-route gate total = 95,290,216 cycles, 12/12 exact
```

| 指标（cycles，q00 代表题插桩 RTL） | baseline | 预测 candidate | 预测范围（±0.1% 记录保护） | 预测加速/降幅 |
|---|---:|---:|---:|---:|
| **主指标：P3 整次会话** | 6,671,159 | **4,754,659** | 4,750,221–4,759,097 | 1.4031× / +40.31% |
| P1 首个 token | 3,652,275 | 2,423,879 | 2,421,341–2,426,417 | 1.5068× / +50.68% |
| P2 每个 token（mean inter-token） | 970,739.3 | 741,613.7 | 740,872.1–742,355.3 | 1.3090× / +30.90% |
| 12 题 RTL 总周期（未插桩） | 132,751,799 | 95,244,669 | 12 题总周期 ±0.1% | 几何 1.396825× / +39.68% |
| 12 题门级重放总周期（期望） | — | 95,290,216 | 12/12 exact，0 mismatch/races | — |

正确性预测：12/12 冻结会话 RTL 与门级 token 一致，门级 `mismatched_cycles=0, races=0`；开放题预期仍为 root5 tokens `[67,69,84,97,90,56,71,51,82,8,4]`（A3.2=0/1，答非所问），tomorrow_weather 同 tokens。

## 复验结果记录规则

- 复验结果文件（未来填写）：`evidence/official_latency2_evidence/nano/nano_verified_summary.json`、`D4_PRIMARY_METRIC.md`、`report/GPU_REPORT.md`。
- 结果记录的 UTC 运行时间：**尚未运行（null）**。
- 任何未来复验结果提交前，`sources/experiments/p3-opt/candidate_nano_sw/report/scripts/verify_preregistration_chronology.py` 必须显示本预注册首次提交时间早于结果提交时间；并记录结果提交 SHA 与运行时间。

## 对下一次真实代码/define 改动的强制要求

任何未来 GPU Nano 代码/define 改动，必须先把新的预注册文件（Markdown + JSON）提交到 `evidence/b2_preregistration/`，写明：改动 ID、基准提交、算式、主指标（P3 完整会话）与三个时间的数值预测及容差、比较条件、正确性判据；提交 SHA 与运行 UTC 时间记录在时间线清单中。JSON 结构化字段见同目录 `next_revision_prereg_20261220.json`。
