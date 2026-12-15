# B2 设计取舍与预测（candidate_nano_sw）

## B2.1 先预测

在现有 `candidate_nano_sw` 目录和 git 记录中**没有找到**改动前写下的算式和预计数值（仅有事后结果和验收/纠正记录）。按清单规则不能事后补造预测，因此 B2.1 暂按“无证据”处理，除非能找到当时带日期/版本的预测记录。

待确认的候选位置：
- `sources/experiments/p3-opt/candidate_nano_sw/README.md`（只有结果，无预测算式）
- `sources/experiments/p3-opt/candidate_nano_sw/CORRECTION.md`（只记录失败/纠正，无预测）
- `sources/experiments/p3-opt/candidate_nano_sw/results.json`（只记录结果）

## B2.2 再验证

没有 B2.1 的预测，无法做“预测-实测”对照；可写的事后对照只有：
- 候选 RTL 实测：P1 1.1101× / P2 1.1125× / P3 1.7185×，几何平均 1.2851×（+28.51%）
- Nano E2E：12,581,881 → 9,530,542 cycles（−24.25%）
- routed gate：失败，0 UART bytes；不能把 RTL 结果当作门级验证

## B2.3 讲取舍（仓库内真实方案对比，不使用 C1 的 E2/F2/F1）

| 方案 | 主要改动 | RTL 正确性 | 算子收益 | Nano E2E | 物理/功耗代价 | 结论 |
|---|---|---|---|---|---|---|
| `candidate`（软件 P3，ROM 兼容） | P3 Q5.11 移位、融合 GEMV、Nano Q22；核心未改 | 1000/1000；12/12 Nano | P1 −13.2% / P2 −16.4% / P3 −29.3% | **130.058 ms，比 baseline 125.819 ms 慢 +3.37%** | 25 banks + top 物理 PASS（setup +0.340 / hold +0.319 ns）；30-seed power PASS；gate 未做 | Nano 不达标（D.4=0），不能作为最终优化 |
| `candidate_cfu`（RTL CFU） | VexRiscv FullCfu + custom-0 Q511/RQ8 + P3/Nano 软件 | 1000/1000；12/12 Nano | 三算子几何平均 **1.4466×（+44.66%）**；P3 2.127× | **8,738,839 cycles（−30.54%）** | **CFU 核心物理/门级/功耗全部未做**（`physical_status=NOT_RUN_FOR_CFU`） | RTL 收益最大，但硬件边界未重签核，不能直接 PROMOTE |
| `candidate_nano_sw`（当前选定） | 保持 VexRiscv 核心；只改固件/ROM，25 ROM bank 重硬化 + top 重布线 | 1000/1000；12/12 Nano | 三算子几何平均 **1.2851×（+28.51%）**；P3 1.7185× | **9,530,542 cycles（−24.25%）** | top 物理 PASS（10 ns setup +0.290 / hold +0.202 ns，DRC 0/antenna 0）；30-seed power PASS（P3 178.027 mW，−3.26%）；**routed gate FAIL** | 软件+Nano 收益均衡，但 routed gate 未通过，当前 `HOLD` |
| `nano-gain` 变体（负结果） | 多种 Claude/软件布局/编译选项 | 12/12 Nano（token 一致） | P3 指令数下降，但 Nano 变慢 | 最好 12,976,863 cycles（比 baseline +3.14%） | 无新的物理签核；只作失败对照 | 说明只微调 P3/缓存布局不能达到 Nano ≥2% 收益 |

结论：`candidate_nano_sw` 相比 `candidate` 解决了 Nano E2E 变慢问题（−24.25% vs +3.37%），相比 `candidate_cfu` 避免了 CFU 核心的物理重做，但代价是仍要重新硬化 ROM bank + 重布线 top，并欠 routed gate 功能回放；这是当前在“可交付物理 + Nano 收益 + 正确性”之间最均衡的方案。
