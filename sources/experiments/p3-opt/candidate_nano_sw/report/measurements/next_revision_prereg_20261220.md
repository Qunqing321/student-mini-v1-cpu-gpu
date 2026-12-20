# CPU Nano 下一次修订（docs/evidence-only）复验预注册（2026-12-20）

- 状态：`PREREGISTERED_AWAITING_REVALIDATION`（尚未运行复验，不声称已有新实测）。
- 基准提交：`53dfbab913d253853584e0816e3585730d799665`。
- 改动范围：仅文档/证据清理（GPU 报告路径与乱码修复、B3.1 方程显示修正、预注册与时间线记录）。CPU `vpath/`、BIOS/ROM、Nano 源码、冻结输入与时钟均未改动。

## 不得倒填的历史披露

本文件是 2026-12-20 新建的前瞻记录，**不改变** 2026-12-16/17 原始主改动缺少动手前独立预测/主指标文件的历史事实，也不得被解释为当年的预注册。原披露见 `b2_chronology_and_provenance.md` §3 与 `report/candidate_nano_sw_report.md` §7。首次提交时间由 git 记录。

## 主指标与三个时间（预测）

候选主要改 P3，主指标固定为 **P3 完整会话时间**（`full_session_cycles`，硬件周期，不用墙钟替代）。同一输入、同一构建、同一计数口径下还需报告：P1 首个 token 时间、P2 每个 token 时间、P3 整次会话时间。

预测依据：本修订不改动源码/固件/ROM/输入，因此确定性硬件周期应等于 v2final 当前冻结实测值。

算式：

```text
candidate_full_session_cycles(revision) = 9,530,424 * (1 + 0) = 9,530,424 cycles
baseline_full_session_cycles(revision)  = 12,581,881 cycles
expected reduction = 1 - 9,530,424 / 12,581,881 = 24.25%
expected speedup   = 12,581,881 / 9,530,424 = 1.3202x
```

| 指标（cycles） | baseline | 预测 candidate | 预测范围（±0.1% 记录保护） | 预测降幅/加速 |
|---|---:|---:|---:|---:|
| **主指标：P3 整次会话** | 12,581,881 | **9,530,424** | 9,520,893–9,539,955 | −24.25% / 1.3202× |
| P1 首个 token | 4,088,885 | 3,118,971 | 3,115,852–3,122,090 | −23.72% |
| P2 每个 token（decode mean） | 798,872.2 | 641,119.9 | 640,478.8–641,761.0 | −19.75% |
| 同会话 RTL baseline 整次会话（辅助） | 12,077,850 | 9,530,424 | 9,520,893–9,539,955 | −21.09% |

正确性预测：12/12 冻结会话 token 逐个一致，天气会话 tokens `67,69,84,97,90,56,71,51,82,8,4`，RTL 与布线后网表 token 相同，record mismatch 0。

## 复验结果记录规则

- 复验结果文件（未来填写）：`nano12/result.json`、`fullsoc/nanosw10_uarthack_nano12_routed_summary.json`、`report/measurements/a2_four_place_summary.json`。
- 结果记录的 UTC 运行时间：**尚未运行（null）**。
- 任何未来复验结果提交前，`scripts/verify_preregistration_chronology.py` 必须显示本预注册首次提交时间早于结果提交时间；并记录结果提交 SHA 与运行时间。

## 对下一次真实代码/固件改动的强制要求

任何未来 CPU Nano 代码/固件/ROM 改动，必须先把新的预注册文件（Markdown + JSON）提交到 `report/measurements/`，写明：改动 ID、基准提交、算式、主指标（P3 完整会话）与三个时间的数值预测及容差、比较条件、正确性判据；提交 SHA 与运行 UTC 时间记录在时间线清单中。JSON 结构化字段见同目录 `next_revision_prereg_20261220.json`。
