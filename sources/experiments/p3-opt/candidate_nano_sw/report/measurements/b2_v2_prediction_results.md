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

## D.5 功耗窗口预注册预测（重跑状态）

- 预测：30/30 窗口完成、output_mismatches=0；平均总功耗相对 v1（P1 178.020 / P2 178.017 / P3 178.027 mW）变化 <0.05%，能量变化 <0.1%，annotation min 约 98.74%。
- 当前 v2 RTL port trace 已生成（`/mnt/e/trace_v2/weather/port-trace-inputs.txt`，SHA-256 `a8e5721b...`，87858 行；console SHA 与 v2 q06 `0a328b14...` 一致），30-window gatesim + OpenROAD power 重跑已启动，待完成后把实测与预测对照补入本节。
- 物理 bank 缺口披露：原始 300×300 registered bank 的 ORFS ODB 已在 2026-12-12 被 500×500 组合 bank 覆盖；D.5 重跑将使用 v2 reconstructed registered gate banks 做 gate replay/SAIF，并在可恢复的物理对象上如实报告 bank 功耗口径，不把覆盖后的组合 bank ODB 冒充原 v1/v2 物理 bank。
