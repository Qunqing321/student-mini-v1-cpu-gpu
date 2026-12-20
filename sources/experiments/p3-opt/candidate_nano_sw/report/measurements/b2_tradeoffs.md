# B2 设计取舍与预测（candidate_nano_sw）

## B2.1 先预测

原主改动的历史事前预测记录在现有 `candidate_nano_sw` 目录和 git 历史中**没有找到**（仅有事后结果和验收/纠正记录）；按清单规则不能事后补造，因此原主改动部分如实披露缺失。

补充了两个真正“先预测、再验证”的预注册实验（算式、预计数值、提交时间均早于实测）：
- `measurements/b2_prediction_new_experiment.md`：`baseline_flags_on` 可加模型预测（P1≈24,916.8 / P2≈41,284.5 / P3≈64,493.3 / Nano≈9,054,600 cycles），实测误差 −20.4% ~ +38.5%，证明源码×flags 强交互。
- `measurements/b2_v2_preregistration.md`（提交 `3afbbf4`，23:50/09:05 预测原件）与 `measurements/b2_v2_prediction_results.md`：v2 BIOS 对 5 个消融变体与 D.5 功耗的预注册预测；v2 D.3 实测误差 ≤0.175%，但严格 ±2 cycles/±500 cycles 区间部分被证伪；D.5 v2final 功耗预测被证伪（相对旧 v1 canonical +3.73%/+4.61%/−0.37%，相对旧 baseline +2.42%/+3.00%/−3.62%），偏差仍有数据解释且低于 5% 晋升上限。

## B2.2 再验证

原主改动历史预测缺失；补充的两个预注册实验（`b2_prediction_new_experiment.md`、`b2_v2_prediction_results.md`）已做预测-实测对照与偏差解释。当前 v2final 终态数据：
- 候选 RTL 实测：P1 1.1101× / P2 1.1125× / P3 1.7185×；清单 D.1 逐题比值几何平均 **1.2769×（+27.69%）**；三算子均值比几何平均 1.2851×（+28.51%）为辅助口径
- Nano E2E：12,581,881 → **9,530,424** cycles（−24.25%，v2 BIOS；v1 历史值 9,530,542 不再使用）
- routed gate：v2final weather 1000/1000 records、0 payload mismatch、11/11 tokens；q00..q11 12/12 sessions、12,000 records、0 mismatch、tokens exact；raw cycles latency-changed，仅做功能/延迟感知比较

## B2.3 讲取舍（仓库内真实方案对比，不使用 C1 的 E2/F2/F1）

| 方案 | 主要改动 | RTL 正确性 | 算子收益 | Nano E2E | 面积 / 物理 / 功耗代价 | 结论 |
|---|---|---|---|---|---|---|
| `baseline`（交付参考） | 冻结 VexRiscv_Full_4k + baseline BIOS | 1000/1000；12/12 Nano | 1.000× | 12,581,881 cycles（125.819 ms） | top area 8,915,120 um²（25 banks total 381,043.16 um²）；setup +0.0648 / hold +0.3252 ns；30-seed power P1/P2/P3 180.297/180.788/184.026 mW | 比较基准 |
| `candidate`（软件 P3，ROM 兼容） | P3 Q5.11 移位、融合 GEMV、Nano Q22；核心未改 | 1000/1000；12/12 Nano | P1 1.152× / P2 1.197× / P3 1.414×（RTL profiling；均值 reduction −13.21% / −16.44% / −29.29%） | **130.058 ms，比 baseline 125.819 ms 慢 +3.37%** | **面积** top 8,938,110 um²（较 baseline +0.258%；25 banks 381,043.16 um² 同 baseline）；**物理** setup +0.3397 / hold +0.3194 ns，DRC 0 / antenna 0；**功耗** 30-seed mean P1/P2/P3 178.798/178.798/178.804 mW（相对 baseline −0.83%/−1.10%/−2.84%），能量 −26.72%/−27.46%/−28.72%；gate 未做 | Nano 不达标（D.4=0），不能作为最终优化 |
| `candidate_cfu`（RTL CFU） | VexRiscv FullCfu + custom-0 Q511/RQ8 + P3/Nano 软件 | 1000/1000；12/12 Nano | 三算子几何平均 **1.4466×（+44.66%）**；P3 2.127×（RTL；P1 1.174× / P2 1.212×） | **8,738,839 cycles（−30.54%）** | **面积/物理/功耗/门级全部未做**（`physical_status=NOT_RUN_FOR_CFU`；需要重新综合/布局布线/签核，不能沿用候选物理视图） | RTL 收益最大，但硬件边界未重签核，不能直接 PROMOTE |
| `candidate_nano_sw`（当前选定，v2final） | 保持 VexRiscv 核心；只改固件/ROM，25 ROM bank 重硬化 + top 重布线 | 1000/1000；12/12 Nano；A2 四格 PASS | 清单 D.1 逐题几何平均 **1.2769×（+27.69%）**；三算子均值比几何平均 1.2851×（+28.51%）为辅助口径；P3 1.7185× | **9,530,424 cycles（−24.25%）** | 面积：top 8,939,200 um²（较 baseline +0.27%，bank total 370,861.73 um²，−2.67%）；top 物理 PASS（v2final：10 ns setup +0.759638 / hold +0.254039 ns，DRC 0 / antenna 0 / PSM clean）；30-seed power PASS（P1/P2/P3 184.662/186.218/177.363 mW，P1/P2 +2.42%/+3.00%，P3 −3.62%，均 <5% 上限）；**routed gate v2final PASS（weather 1000 + q00..q11 12/12 sessions）** | 软件+Nano 收益均衡，物理/功耗/功能闭环，**PROMOTE** |
| `nano-gain` 变体（负结果） | 多种布局/编译选项 | 12/12 Nano（token 一致） | P3 指令数下降，但 Nano 变慢 | 最好 12,976,863 cycles（比 baseline +3.14%） | 无新的物理签核；只作失败对照 | 说明只微调 P3/缓存布局不能达到 Nano ≥2% 收益 |

结论：`candidate_nano_sw` 相比 `candidate` 解决了 Nano E2E 变慢问题（−24.25% vs +3.37%），相比 `candidate_cfu` 避免了 CFU 核心的物理/面积/功耗重做；代价是重新硬化 25 个 ROM bank + 重布线 top（top 面积 +0.27%，P1/P2 瞬时平均功耗 +2.42%/+3.00% 但能量和流量均下降，均低于 5% 上限）。这是当前在“可交付物理 + Nano 收益 + 正确性”之间最均衡的方案，最终 v2final 已完成全部签核并 PROMOTE。
