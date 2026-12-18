# B2.1/B2.2 预注册实验 2 实测结果：v2 BIOS 对 D.3 消融与 D.5 功耗的影响

预测记录：`b2_v2_preregistration.md`（SHA-256 `b0a02d55edcebbc8aee9394f8ecfa0a6a57c6b8367e13f3245f368942a055cb0`，提交 `3afbbf4`，写入时间 2026-12-17 09:05:46 +08:00，早于 v2 消融回放运行时间 10:54–11:01）。
回放使用未改动的 `VexRiscv_Full_4k` RTL + v2 BIOS 变体 + 同一 q06 天气输入。
实测文件：`d3_ablation_results_v2.json` / `d3_ablation_results_v2.csv`，日志打包在 `report/logs/ablation_v2_*_console.log` 与 `report/logs/ablation_v2_*_bios.bin`。

## D.3 v2 实测（1000/1000 records，payload vs golden 0 mismatch，11/11 tokens 一致）

| 变体 | P1 v2 mean | P2 v2 mean | P3 v2 mean | Nano v2 cycles | 相对 v1 的 Δ(P1/P2/P3/Nano) | 预注册预测误差 |
|---|---:|---:|---:|---:|---|---|
| `full_check` | 22,074.71 | 36,707.86 | 45,167.45 | 9,530,424 | -0.54 / +0.59 / -0.12 / -118 | 已知锚点（0%） |
| `p3_only` | 23,143.29 | 40,372.01 | 52,400.78 | 10,575,856 | -0.75 / -0.38 / +3.81 / -3,487 | -0.001% / -0.002% / +0.008% / -0.032% |
| `nano_only` | 20,776.78 | 32,595.24 | 79,956.12 | 9,218,161 | -4.08 / -14.26 / +139.27 / +1,917 | -0.017% / -0.046% / +0.175% / +0.022% |
| `flags_off` | 21,654.83 | 36,245.99 | 58,320.28 | 13,057,905 | -9.79 / -13.31 / +26.46 / +82 | -0.043% / -0.038% / +0.046% / +0.002% |
| `baseline_flags_on` | 19,844.40 | 33,804.68 | 89,366.72 | 10,911,729 | -1.20 / -0.09 / +14.32 / +518 | -0.003% / -0.002% / +0.016% / +0.006% |

全部 5 个变体 1000 records 的 status/primitive/bits/selected 彼此及对 golden **0 mismatch**，11 tokens 完全一致；`full_check` console 与 v2 候选 `nano12/q06-console.log` 的 SHA-256 完全相同（`0a328b14...`）。

## 偏差分析（B2.2，如实记录）

- 预注册假设“v2-v1 BIOS 时序偏移可与源码/flags 简单相加”，预测各变体 operator 偏移 ±2 cycles、Nano 偏移 ±500 cycles。
- 实测结果：所有算子均值和 Nano 的相对预测误差都很小（最大 0.175%，绝对 <140 cycles / <3,500 cycles），**方向/数值量级模型可用**；
- 但严格区间假设被证伪：`nano_only` P3 +139.27 cycles、`flags_off` P3 +26.46 cycles、`baseline_flags_on` P3 +14.32 cycles，以及 `p3_only` Nano -3,487 cycles、`nano_only` Nano +1,917 cycles 都超过预测区间。说明 BIOS 代码/时序偏移会与不同源码/flags 的代码布局产生交互，不是可加的固定常数；后续若使用 cycle 级精确结论，必须对目标变体重跑，而不能拿 `full_check` 的偏移外推。
- 同时，payload 与 tokens 完全不受影响，支持“v2 只改 UART driver，不改变 P3/Nano 计算与数值结果”的对象级结论（`firmware_workaround/object_diff.json`）。

## D.5 功耗窗口预注册预测（v2final 实测，预测部分被证伪）

- 预注册预测：30/30 窗口完成、output_mismatches=0；平均总功耗相对旧 v1 canonical（P1 178.020 / P2 178.017 / P3 178.027 mW）变化 <0.05%，能量变化 <0.1%，annotation min 约 98.74%。
- v2final 实测（`power_activity_results.json`，30-record PASS，top + 25 v2final bank physical ODB，无 legacy bank 复用）：
  - 窗口/功能预测命中：30/30 窗口完成，output_mismatches total **0**；
  - 平均总功耗 P1 **184.662** / P2 **186.218** / P3 **177.363 mW**；相对旧 v1 canonical（178.020/178.017/178.027 mW）变化 **+3.731% / +4.607% / -0.373%**；相对交付 baseline（180.297/180.788/184.026 mW）为 **+2.42% / +3.00% / -3.62%**；
  - 能量平均 P1/P2/P3 23.23/23.46/58.80 uJ；能量相对旧值变化 -24.59% / -24.49% / -40.46%；
  - annotation min **98.6267%**。
- 偏差分析（B2.2）：预测要求总功耗变化 <0.05%、能量 <0.1%，实测瞬时功耗相对旧 baseline P1/P2 上升到 +2.42%/+3.00%、P3 -3.62%，能量下降 -24.59%/-24.49%/-40.46%——**“物理对象不变、仅 BIOS 小改动”的可加假设被证伪**。原因是旧 D.5 的 v1canonical 物理/活动基础与 v2final 完整重建的 top+bank 物理对象及 v2 BIOS 正常执行 workload 的活动不同；旧实现可能处于非 workload 活动状态（同时旧 gatesim 只做 activity-only、checked_cycles=0）。该偏差仍 <5% 晋升上限，且能量全部下降；v2final 结果作为最终 D.5 证据，不沿用旧 bank ODB/旧 activity。
- 原 300×300 bank ODB 被覆盖的旧披露已通过 v2final 完整物理重建与 30-window 重跑消除于当前证据。
