# B3.2 / B3.3 / B4 / C 章节草稿（candidate_nano_sw）

## B3.2 测试条件

| 条件 | 取值 | 证据 |
|---|---|---|
| 工艺/库 | sky130hd，`sky130_fd_sc_hd__tt_025C_1v80.lib` | `power_activity_results.json`、`logs/nanosw_6_finish.rpt` |
| 电压 | 1.8 V | 同上 |
| 温度 | 25 °C | 同上 |
| 工艺角 | tt | 同上 |
| 工作频率/周期（CPU top / power） | 100 MHz / 10 ns | `physical/top_physical_results.json`、`power_activity_results.json` |
| full SoC 物理约束 | 12 ns / 83.33 MHz（不可当作 10 ns 签核） | `physical/fullsoc_physical_results.json` |
| 功耗活动窗口 | 30 个 P1/P2/P3 traffic-counter 窗口；窗口起止由固件计数器定义； instrumentation 偏差 93/94/96 cycles | `power_activity_results.json` |
| 功耗活动来源 | routed top + 25 routed ROM banks 的门级活动回放；annotation min 98.7445%；OpenRAM macro internal power 未计入 | `power_activity_results.json` |
| RTL/门级口径 | 功能证据为 RTL boundary replay；routed gate 当前 FAIL；门级为失败记录不是通过 | `release-entry.json`、`CORRECTION.md` |
| 新 10×10 routed flopmap top | 1 MHz（1000 ns）；独立 STA setup +344.74 ns（MET），hold 0.00（VIOLATED）；GDS DRC 0；antenna 36,768 pin violations；`6_report` 失败于 PSM-0069 bank_24/VDD；`6_final.sdc` 未生成 | `measurements/routed10_physical_status.md`、`STATUS_ADDENDUM.md` |
| 时序仿真假设 | 门级功能回放是零延迟仿真；时序由 OpenSTA STA 保证 | `physical/fullsoc_physical_results.json`、`CORRECTION.md` |

## B3.3 正确性论证

- 标准答案：`data/golden/vectors.jsonl`（冻结 1000 条记录的全部位模式和状态）。
- 比较方法：CPU 逐记录比较 status、output bits、selected ids、primitive witness；RTL 侧在 12 个独立 Nano 会话中各跑完 1000 条记录，共 12,000 次检查，0 mismatch（`nano12/verification.json`）。
- Nano：12 道冻结题 token 逐个与 golden 比较，12/12 完全一致；天气会话 tokens 为 `67,69,84,97,90,56,71,51,82,8,4`（`nano12/result.json`）。
- 数值契约：INT8 输入、INT32 累加、Q5.11 分数差、Q1.15 指数、BF16-RNE 输出；requantization 为先 RNE 再饱和到 INT8（`SPEC.json` `numeric`）。
- 当前缺口：上述是 RTL/行为证据；routed gate 没有通过，不能当作门级正确性证据（`release-entry.json`：`candidate_gate_1000=false`）。

## B4.1 一图一论点（报告组织约定）

每张/每表只服务一个论点：例如 B1 逻辑努力表只说明手算与 STA 的逐级偏差；B1 Elmore 表只说明长连线 RC 估算误差；B3 时序方程只证明 slack 与 STA 报告一致；D.1 表只说明三个算子各自的周期收益。不使用无结论的截图。

## B4.2 口径不混

- 硬件周期 ÷ 100 MHz 得到硬件时间；仿真 wall-clock（如 Verilator/OpenROAD 运行时间）单独写，且不作为硬件性能。
- 10 ns top 与 12 ns fullsoc 分开：前者是 CPU top 100 MHz 签核，后者是 full SoC 物理/GDS 结果；不拿 12 ns fullsoc 冒充 10 ns 重新签核。
- RTL boundary replay 与 routed gate replay 分开命名，不把前者写成后者。

## B4.3 来源与未完成

- 引用/来源：baseline 包 `student-mini-v1-cpu-gpu`、candidate `sources/experiments/p3-opt/candidate_nano_sw`、旧候选 `candidate`/`candidate_cfu`/`nano-gain`；外部工具：OpenROAD/ORFS、OpenSTA、Verilator、KLayout、OpenRAM。
- 哪些是包自带、哪些新改：baseline 数据/物理/功耗/释放文件不改；`candidate_nano_sw` 新增固件/ROM、25 bank 重硬化、top 重布线、RTL/power/物理证据；本补充目录新增手算/消融/报告。
- 未完成：routed gate 功能回放未通；未做 10 ns fullsoc 重新签核；未做带延迟门级仿真；CPU workload power 的 SAIF 来自 routed top 而非完整功能 gate（因为 gate FAIL）；B2.1 无改动前预测记录。

## C1 原理理解

- P1 稀疏注意力：Top-K 索引 + 分页 KV + 在线 softmax；P2 分段注意力：split-KV 后按 `m=max(m_i)`、`l=sum exp(m_i-m) l_i` 合并，split ∈ {1,2,4}；P3 W8A8 MoE SwiGLU：`down(SiLU(gate·x) ⊙ up·x)`，gate/up 投影融合，INT8×INT8→INT32 累加，Q5.11/Q1.15/FP32 scale，RNE 饱和 INT8，输出 BF16-RNE。依据：`SPEC.json`、`vpath/*.c`。
- 数值流：输入 INT8 → INT32 点积 → score_delta(Q5.11)/exp(Q1.15)/FP32 scale → RNE→INT8 → BF16-RNE。候选不改数值合同：`SPEC.json` `numeric` + `results.json` 的 1000/1000 位精确检查。
- CPU vs GPU：CPU 为 VexRiscv RV32IM 标量流水线、4 KiB I/D cache、程序在 25 个片上 ROM bank；GPU 为 Vortex 1c2w4t SIMT。当前候选只改 CPU 固件/ROM，不改 CPU core/ISA/cache；因此 P1/P2 也因共享 `operator_scalar.c` 的 Q5.11 shift 受益，P3/Nano 受益更大。
- 配置边界推断：`student_mini_scalar.c` 的 16×16 特化要求 hidden/intermediate=16、rows≤2、expert<2，否则走 baseline 路径；ROM 容量 12,800 words，candidate 12,420 words（余 380 words），超过则无法装入（依据 `README.md`、`results.json` `rom`、源码）。

## C2 瓶颈

- 基线均值周期：P1 24,506.2、P2 40,836.5、P3 77,619.5；候选：P1 22,075.2、P2 36,707.3、P3 45,167.6（`results.json`）。
- 合计 1000 题周期从 47,585,882 降到 34,670,602（−12,915,280 cycles，−27.14%）。其中 P3 贡献约 10.71M cycles（330×(77,619.5−45,167.6)=10.71M），占总降幅约 82.9%，说明 P3 计算是主要瓶颈；P1/P2 合计约 2.20M cycles。
- 访存流量：ibus 15,287,872→8,076,832 bytes（−47.17%），dbus 7,344,766→6,793,254（−7.51%），说明取指/代码布局是重要辅助瓶颈；P3 循环代码缩短与 `--gc-sections` 使指令流量大幅下降。
- 关键路径（静态时序）：10 ns top 最差 setup 为 `data_mem_quad0.0.0.storage → VexRiscv.dBusWishbone_DAT_MISO_regNext[22]`，slack +0.290 ns（12.72−12.43）；12 ns fullsoc 最差为 `data_mem_quad3.0.0.storage → dfi_p0_wrdata[112]`，slack +0.071 ns（11.50−11.43）。关键路径位于 SRAM 读出到数据总线/DFI 输出，不在 P3 组合计算内部。
- 由此预测：继续减少 P3 软件周期会继续降低 P1/P2/P3 总周期；整会话收益小于算子收益（P3 算子 −41.8% vs Nano E2E −24.25%），因为会话还包含 P1/P2、RMSNorm、LM head、路由和运行开销。该方向与实测一致；但改动前预测记录缺失（B2.1）。

## C3 实验设计

- 控制变量：基线/候选使用相同 input SHA、相同 seeds（1..10）、相同 100 MHz（功耗/顶层）/12 ns（fullsoc 单独标注）、相同冻结模型；候选只替换 firmware/ROM 与重布线，不改 core/ISA/cache。
- 消融/对照素材：
  - `nano-gain` 中多组变体（保持相同 image/inputs/RTL replay）：compact unroll+P3 split 12,976,863 cycles（+3.14%）、candidate scalar/operator+baseline Nano 13,368,849（+6.25%）、baseline scalar+operator+candidate Nano 13,391,902（+6.44%）等，说明单独微调 Nano/编译器不能解释负结果。
  - 方案对比（B2.3）覆盖软件 P3 `candidate`、CFU `candidate_cfu`、当前 `candidate_nano_sw`、负结果 `nano-gain`，避免把单一路线收益当成普适结论。
- 替代解释检查：routed gate 失败排除了“RTL 收益自动适用于门级”；测试了 flopmap（226 records，10 条 BAD_LENGTH）、async bank+flop cache（149 records，同 10 条 BAD_LENGTH）、trace harness OOM，并记录了 10 条记录共同原因（DMA/参考 SDRAM 可见性/初始化），见 `fullsoc_physical_results.json`。
- 测量边界：annotation 98.7445%；OpenRAM internal power 排除；功率窗口统计含 instrumentation 93/94/96 cycles；门级零延迟；RTL boundary replay 与 routed gate 明确分开；B1 手算模型用 SPEF/STA 验证边界见 B1.4。

## C4 反思与迁移

- 手算模型失效点（有数据）：逻辑努力模型未计入连线电容，10 ns 关键路径手算 3.59 ns vs STA 4.68 ns（-23.3%），其中 net19540 单网连线 0.63 ns；Elmore 分布 RC 近似与 STA 偏差 +13.8%/-17.8%；αCV²f 线电容估算仅占 switching 的 19.4%，因为忽略 clock/sequential internal（76 mW/84.7 mW）。依据：B1 表。
- 失败反思：routed gate 失败根因是存储 mapping 语义（同步 SRAM macro vs RTL 异步读）而非 P3 优化逻辑；修复必须做同步存储 RTL 适配或门级等价 storage macro，并重新测周期与重新签核，不能只改仿真脚本。
- 迁移预测（可验证）：
  1. 若换到互连 RC 更高/驱动更弱的工艺，SPEF 连线延时占比会从当前 1.09/4.68 ns（约 23%）上升，B1 逻辑努力模型低估会加剧；验证方法：用同网表抽取新工艺 SPEF 重新跑 STA，比较连线延时占比。
  2. 若把 I-cache 增大到显著大于当前 4 KiB，候选的 ibus 收益应缩小（因为当前 −47.17% ibus 很大程度来自取指路径/代码布局）；验证方法：同一 firmware 在不同 I-cache 配置的 RTL 复现，比较 ibus bytes 与 P1/P2/P3 cycles。
  3. 若把存储映射改为显式同步读流水且保持功能等价，cycles 会增加，当前 RTL 的 −41.8% P3/−24.25% Nano 不能直接沿用，必须重测；验证方法：同步化后同样 1000 records + 12 Nano sessions 重跑（当前尚未完成，标记为待验证）。
