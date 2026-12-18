# C.2 预注册实验：P3 fused-u2 瓶颈预测与 RTL 实测（2026-12-18）

> 性质：**辅助因果实验（RTL）**，不改现有 v2final 候选证据/发布状态。预测原件先于构建/运行提交：`report/measurements/c2_experiments/c2_preregistration.md`（SHA-256 `e2d7bc46aaf7f6a714fdabbd6e8299ddf7e8d11db36531f0284dba73aa7af0fa`，提交 `8a398d8`，时间 2026-12-18 12:28:49 +0800）；随后才构建 BIOS（12:29）并运行 RTL。

## 单因素改动

仅修改候选 BIOS Makefile 的 P3 scalar 编译开关：

```diff
- -DP3_UNROLL=1 -DP3_SPLIT_GATE_UP=1
+ -DP3_UNROLL=2 -DP3_SPLIT_GATE_UP=0
```

其余 flags（`-DP3_LIB_Q5=0 -DP3_LIB_Q22=1 -DNANO_LIB_Q5=1 -DNANO_LIB_Q22=1`）、`vpath/` 源码、Nano 对象、BIOS 其他部分、输入/时钟/模型完全不变。目标：把 gate/up 两次 dot 合成一次 fused 循环并 2 路展开，降低 P3 kernel 循环控制/取指开销。

- 构建 BIOS：12,454 words / 49,816 bytes（≤12,800 words，SHA `b20fa809...`），日志 `logs/c2_fused_u2_make.log`，二进制 `logs/c2_fused_u2_bios.bin`。
- 运行：同一 `/mnt/e/sram_uarthack/rtl_v2/obj/Vcpu_boundary_replay` + q06 输入/时钟（1000 records + weather Nano 11 tokens），输出 `logs/c2_fused_u2_console.log`（SHA `fb8576dc...`），结果 `c2_experiment_results.json`。

## 预测 vs 实测

| 指标 | 预注册预测 | 实测 | 结果 |
|---|---|---|---|
| P3 mean instructions | 动态指令减少 9.5%~13.3%（2,500~3,500 条/记录） | 26,395.8 → **23,416.3**（**−11.29%**） | ✅ 在预测范围内 |
| P3 mean cycles | 45,167.45 → 41,600~43,000（中心 42,300，−5.0%~−7.9%） | 45,167.45 → **41,516.96**（**−8.08%**，点误差 −1.85%） | 略优于范围上限（多省 0.18%） |
| P1 mean cycles | 保持不变（±0.2%） | 22,074.71 → **21,383.87**（**−3.13%**） | ❌ 未预测到布局收益 |
| P2 mean cycles | 保持不变（±0.2%） | 36,707.86 → **35,046.69**（**−4.53%**） | ❌ 未预测到布局收益 |
| 三算子几何平均 vs baseline | 1.2851× → **1.3135×**（范围 1.307~1.321×） | **1.3566×（+35.66%）** | ❌ 高于范围（因 P1/P2 布局收益）；相对 v2 候选 1.2851× 为 +5.56% |
| Nano E2E cycles | 9,490,000~9,505,000（中心 9,495,000，−0.29%~−0.46%） | **9,538,585**（+8,161，+0.086%） | ❌ 预测前提错误（见下） |
| 正确性 | 1000/1000 payload 一致、11/11 tokens 一致 | **1000/1000 0 mismatch；11/11 tokens 一致** | ✅ |

## 偏差解释（数据支持）

1. **P3 瓶颈模型成立**：实测 P3 指令数 −11.29% 落在预测的 9.5~13.3% 内，P3 cycles −8.08% 接近预测区间（略优于上限）；说明把 P3 的循环迭代数/动态指令作为主瓶颈，能够定量预测该 kernel 改动的大部分收益。
2. **P1/P2 的额外下降来自代码布局而非 kernel 改动**：只改了 `student_mini_scalar.o` 的 P3 编译开关，P1/P2 源码与调用未变；但 P1/P2 指令数几乎不变（12,476.4→12,468.8、19,545.5→19,557.4），cycles 却分别 −3.13%/−4.53%。这是 BIOS 链接地址/代码布局引起的 I-cache/取指 stall 变化（与 B2.2 的“源码×flags/布局强交互”一致），不能解释为 P1/P2 算法变快；严格模型需要把 I-cache/布局状态纳入。
3. **Nano 预测前提错误**：预注册时假设 Nano 的 P3 算子使用被改的 `student_mini_scalar.c` P3 kernel；实际上 Nano 走独立的 `student_mini_native_nano.c` 对象（`NANO_LIB_Q5=1` 等 flags 未变）。因此 Nano 的 op3 只从 557,507→558,147（+0.11%），op1/op2 也仅随布局小幅变化（280,452→283,001、518,736→534,958），总 E2E +0.086% 而非预测的下降。该结果修正了对 Nano P3 来源的归因，也界定了 C.2 预测模型的适用范围：**只有被改对象实际执行的代码路径才满足 kernel 级预测，布局和对象归属必须单独考虑**。
4. 正确性预测全部命中：1000 records payload/status/selected/primitive 与 v2 候选一致，11/11 weather tokens 一致，BIOS 12,454 words 仍装得下 25×512 ROM。

## 结论

- C.2 的“先预测、再 RTL 实测、逐项核对并解释偏差”闭环完成：P3 主瓶颈定量预测成立（指令数落区间、cycles 接近区间），P1/P2 与 Nano 的偏离均有数据支持的原因（布局/I-cache、对象归属），并给出适用范围。
- 该变体仅作为辅助实验证据，不替换 v2final 发布证据；若要采用它，需重新跑 A2 四格、D.3/D.5、物理签核与功耗等全部晋升门。
