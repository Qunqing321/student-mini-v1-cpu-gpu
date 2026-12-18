# C.2 预注册实验：P3 fused + 2-way unroll 的瓶颈预测与 RTL 实测核对

- 预注册时间：**2026-12-18 12:28:41 +08:00**
- 现有基线（v2final candidate，q06 RTL，`d3_ablation_results_v2.json`）：
  - P1 mean **22,074.71** cycles，P2 mean **36,707.86** cycles，P3 mean **45,167.45** cycles；
  - 三算子对交付 baseline 的几何平均 **1.2851×（+28.51%）**；
  - Nano weather E2E **9,530,424** cycles；其中 weather q06 的 P3 算子段约 **557,507** cycles（占会话约 5.85%）。
- 变更（只改这一个因素）：把 candidate BIOS Makefile 的 P3 scalar 编译开关从
  - `-DP3_UNROLL=1 -DP3_SPLIT_GATE_UP=1`
  - 改为 `-DP3_UNROLL=2 -DP3_SPLIT_GATE_UP=0`
  - 其余 flags（`-DP3_LIB_Q5=0 -DP3_LIB_Q22=1 -DNANO_LIB_Q5=1 -DNANO_LIB_Q22=1`）、vpath 源码、Nano 对象、BIOS 其他部分、输入/时钟/模型完全不变；目标是把 gate/up 两次 dot 合成一次 fused 循环并 2 路展开，降低 P3 kernel 循环控制/取指开销。

## 预测（写于构建/运行该变体之前）

### 1. 瓶颈模型与算式

- 当前 P3 每个输出 `j` 做 gate/up 两个独立 dot（各 16 次循环迭代，共 32 次迭代/输出），每个 P3 记录 `rows≈1.97`（330 条中 320 条 rows=2、10 条 rows=1），每行 16 个输出 `j`。
- 改成 fused u2 后，每输出循环 8 次、每次同时算 2 对 gate/up；每输出少 `32−8=24` 次循环迭代。按每次迭代约 4 条循环控制/地址递增指令估计，每输出节省约 `24×4=96` 条指令，每行节省 `96×16=1536` 条指令，每条 P3 记录（rows≈1.97）约节省 **3,025** 条动态指令（范围 2,500~3,500），约占当前 P3 平均指令数 26,396 的 **9.5~13.3%**。
- 当前 P3 `cycles/instructions = 45,167/26,396 ≈ 1.71`，含取指/缓存 stall；不能把指令节省等比例视为 cycle 节省，保守取 **40~60% 的指令比例** 转化为 cycle 收益，预测 P3 mean cycles 下降 **5.0%~7.9%**，中心估计 **约 42,300 cycles**（区间 **41,600~43,000**）。
- P1/P2 不执行 P3 kernel 源码，预测 P1/P2 mean cycles **保持不变**（±1 cycle 以内，允许代码布局引起 <0.2% 抖动）。
- 三算子几何平均：若 P3≈42,300，则对交付 baseline 的几何平均从 1.2851× 升到 **约 1.3135×（+31.35%）**（预测范围 1.307~1.321×，即相对当前 +1.7~2.8%）。
- Nano E2E：只有 P3 算子段（约 557,507 / 9,530,424 cycles）缩短；若 P3 算子 −5.0~−7.9%，预测 E2E 缩短 **约 0.29%~0.46%**，即 **9,490,000~9,505,000 cycles**（中心约 9,495,000）。
- 正确性预测：1000/1000 records 的 payload bits/status/selected/primitive 与 v2 candidate 完全一致；11/11 weather tokens 一致；BIOS 仍 ≤12,800 words。

### 2. 验证方式

- 用同一 `/mnt/e/ablation_v2/build_bios_variant.sh` 流程构建新 BIOS（只替换上述 P3 编译开关），按候选 v2 RTL 同一 `Vcpu_boundary_replay` + q06 输入/内存/时钟运行，解析 1000 records 与 Nano tokens，将实测与上述预测逐项对照；结果保存到 `c2_experiment_results.json`、日志 `report/logs/c2_fused_u2_console.log`。
- 该变体只作为 C.2 预注册因果实验，不改现有 v2final 候选证据/RTL/物理/功耗/发布状态。
