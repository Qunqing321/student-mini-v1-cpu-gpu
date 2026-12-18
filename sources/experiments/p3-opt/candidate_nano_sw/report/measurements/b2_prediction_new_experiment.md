# [HISTORICAL] B2.1/B2.2 新实验 1 预测与实测（v1-BIOS，先预测再验证）

> **HISTORICAL（v1-BIOS，不参与当前 v2final 评分证据）**：本文是 2026-12-16 补充实验 1（v1-BIOS 下 `baseline_flags_on`）的历史记录；文中旧 v1 数值（`flags_off` 13,057,823、`baseline_flags_on` 10,911,211、P1/P3 等）已被 v2 BIOS 重绑结果取代。当前 v2 数值见 `d3_ablation_results_v2.json`、`d3_ablation.md` 与 `b2_v2_prediction_results.md`（`flags_off` 13,057,905、`baseline_flags_on` 10,911,729、P1 19,844.40 / P2 33,804.68 / P3 89,366.72）。原始预测方法仍作为“先预测后实测”的历史证据保留，不编造替换。

> 说明（2026-12-17）：这是补充实验 1（v1-BIOS 下的 `baseline_flags_on`）。随后又新增并提交了实验 2（`b2_v2_preregistration.md` / `b2_v2_prediction_results.md`），用于 v2-BIOS 消融与功耗版本残余重跑；两个实验都保留了先预测后实测的证据，原主改动历史预测缺失仍未编造。

- 预测记录时间：2026-12-16 23:50:57 +08:00（构建和回放开始之前）
- 实验名：`baseline_flags_on`
- 改动：三份源码全部使用 frozen baseline（`sources/software/student_mini_scalar.c`、`student_mini_native_nano.c`、`operator_scalar.c`），但 BIOS Makefile 使用 `candidate_nano_sw` 的编译选项（Nano object `-O2`、`-ffunction-sections -fdata-sections`、`-Wl,--gc-sections`、相同 `-D` 宏；基线源码忽略宏）
- 构建版本（回放前）：`bios.bin` 48,272 bytes = **12,068 words**，SHA-256 `1884cdf59c29749bf8c1002eb496cb02166ca57daaf6fdab901ba0b6f70801e3`

## 预测方法与算式

已有两组同 harness 实测：
- baseline（frozen源码 + baseline flags）：P1 24,506.2 / P2 40,836.5 / P3 77,619.5 / Nano 12,581,881
- `flags_off`（candidate源码 + 无 `-O2`/gc-sections）：P1 21,664.62 / P2 36,259.30 / P3 58,293.82 / Nano 13,057,823
- `full_check`（candidate源码 + candidate flags）：P1 22,075.25 / P2 36,707.27 / P3 45,167.57 / Nano 9,530,542

采用可加效应模型：

```text
Δflags(源码) = full_check - flags_off
P1 flags 效应 = 22,075.25 - 21,664.62 = +410.63 cycles
P2 flags 效应 = 36,707.27 - 36,259.30 = +447.97 cycles
P3 flags 效应 = 45,167.57 - 58,293.82 = -13,126.25 cycles
Nano flags 效应 = 9,530,542 - 13,057,823 = -3,527,281 cycles

预测 baseline_flags_on = baseline + Δflags
```

预测值：
- P1 ≈ 24,506.2 + 410.63 = **24,916.8 cycles**
- P2 ≈ 40,836.5 + 447.97 = **41,284.5 cycles**
- P3 ≈ 77,619.5 − 13,126.25 = **64,493.3 cycles**
- Nano ≈ 12,581,881 − 3,527,281 = **9,054,600 cycles**

预期方向：如果编译选项是 Nano 收益的主要来源，则 baseline 源码配上 candidate flags 也应当明显低于 baseline 的 12,581,881 cycles；若实测接近 baseline，则说明 Nano 收益主要来自源码而非 flags。

## 实测结果（同一 weather 输入、同一 Vcpu_boundary_replay）

- 1000/1000 records，status/primitive/bits/selected 与 full_check 0 mismatch；Nano status=0 count=11，11 tokens 与 golden 完全一致
- P1 mean = **19,845.60 cycles**
- P2 mean = **33,804.77 cycles**
- P3 mean = **89,352.40 cycles**
- Nano E2E = **10,911,211 cycles**（baseline 12,581,881 → 缩短 **13.28%**）

## 预测 vs 实测对照

| 指标 | 预测 | 实测 | 误差（实测-预测）/预测 | 方向 |
|---|---:|---:|---:|---|
| P1 mean cycles | 24,916.8 | 19,845.60 | **−20.4%** | 实测比预测快 |
| P2 mean cycles | 41,284.5 | 33,804.77 | **−18.1%** | 实测比预测快 |
| P3 mean cycles | 64,493.3 | 89,352.40 | **+38.5%** | 实测比预测慢（甚至比 baseline 77,619.5 慢 15.1%） |
| Nano E2E cycles | 9,054,600 | 10,911,211 | **+20.5%** | 实测比预测慢 |

## 偏差解释（B2.2）

1. 可加模型假设 flags 对源码的效果与 baseline/candidate 源码无关，但实测显示强交互：
   - 同样 candidate flags 下，baseline 源码 P3 = 89,352.4（比 baseline 慢 +15.1%），而 candidate 源码 + flags（`full_check`）P3 = 45,167.57；说明 P3 收益必须由 P3 scalar/operator 源码与 flags/代码布局共同产生，不能把 flags 效应直接加到 baseline 上。
   - P1/P2 则在 baseline 源码 + flags 下大幅下降（24,506→19,846；40,837→33,805），说明 `--gc-sections`/代码布局对 P1/P2 取指有独立影响，且单独作用比在 candidate 源码上更大（负的交互项）。
   - Nano：baseline+flags 已从 12,581,881 降到 10,911,211（−13.28%），证明 flags/布局是 Nano 收益的重要来源；但只有完整 candidate（Nano expert 源码 + flags）才达到 9,530,542（−24.25%），说明 Nano expert 源码贡献了剩余部分。
2. 结论：预测方向大体正确（flags 确实显著改变 Nano/P1/P2/P3），但可加性模型失效，必须用“源码 × flags/布局”的交互模型解释；这本身构成一次有数据的预测偏差分析（B2.2），并说明后续优化/报告不能假设各项收益线性可加。
