# B3.2 / B3.3 / B4 / C 章节草稿（candidate_nano_sw）

> **最终状态提示（2026-12-18 v2final）**：本文是分节草稿，其中旧 10 ns top 时序（+0.290/+0.202 ns）、旧 12 ns fullsoc 数据、以及“routed gate 当前 FAIL/HOLD/待完成”等句子为历史过程记录。当前最终交付为 `PROMOTE`：v2final top setup **+0.759638 ns** / hold **+0.254039 ns** / DRC 0 / antenna 0 / PSM clean；25 banks DRC/antenna 0；D.5 30-window power P1/P2/P3 **184.662 / 186.218 / 177.363 mW**；v2final routed-gate weather **1000/1000 records** + q00..q11 **12/12 sessions** PASS；D.3 v2 五变体全部 1000/1000 records。最终状态以 `candidate_nano_sw_report.md`、`README.md`、`evidence_map.md` 与 `../release-entry.json` 为准。

## B3.2 测试条件

| 条件 | 取值 | 证据 |
|---|---|---|
| 工艺/库 | sky130hd，`sky130_fd_sc_hd__tt_025C_1v80.lib` | `power_activity_results.json`、`logs/nanosw_v2final_6_finish.rpt` |
| 电压 | 1.8 V | 同上 |
| 温度 | 25 °C | 同上 |
| 工艺角 | tt | 同上 |
| 工作频率/周期（CPU top / power） | 100 MHz / 10 ns | `physical/top_physical_results.json`、`power_activity_results.json` |
| full SoC 物理约束 | 12 ns / 83.33 MHz（历史 fullsoc 对象，不可当作 10 ns 签核） | `physical/fullsoc_physical_results.json` |
| 翻转率/活动率 | 30 个窗口的功耗动态活动来自逐周期门级活动回放（SAIF annotation min 98.6267%）；手算对照用 P1 seed1 窗口平均翻转率 α = total_toggles/(total_pins×cycles) = 132,901,647/(417,768×12,958) = **0.02455 toggles/pin/cycle**（P2/P3 seed1 为 0.026514/0.023269） | `power_activity_results.json`、`measurements/b1_handcalc.md` §B1.3、`measurements/b1_power_alpha_cv2f_data_v2final.csv` |
| 功耗活动窗口 | 30 个 P1/P2/P3 traffic-counter 窗口；窗口起止由固件计数器定义； instrumentation 偏差 93/94/96 cycles | `power_activity_results.json` |
| 功耗活动来源 | v2final routed top + 25 v2final routed ROM banks 的门级活动回放；annotation min 98.6267%；OpenRAM macro internal power 未计入 | `power_activity_results.json` |
| RTL/门级口径 | 当前最终：RTL boundary replay 1000/1000 + v2final routed gate weather 1000/1000 + q00..q11 12/12 PASS；旧 fullsoc/旧 boundary-10 的 FAIL 仅为历史记录 | `release-entry.json`、`results.json`、`fullsoc/nanosw10_uarthack_*_summary.json`、`CORRECTION.md` |
| 新 10×10 routed flopmap top（历史） | 1 MHz（1000 ns）；独立 STA setup +344.74 ns（MET），hold 0.00（VIOLATED）；GDS DRC 0；antenna 36,768 pin violations；`6_report` 失败于 PSM-0069 bank_24/VDD；`6_final.sdc` 未生成 | `measurements/routed10_physical_status.md`、`STATUS_ADDENDUM.md` |
| 时序仿真假设 | 门级功能回放是零延迟仿真；时序由 OpenSTA STA 保证 | `physical/fullsoc_physical_results.json`、`CORRECTION.md` |

## B3.3 正确性论证

- 标准答案：`data/golden/vectors.jsonl`（冻结 1000 条记录的全部位模式和状态）。
- 比较方法：CPU 逐记录比较 status、output bits、selected ids、primitive witness；RTL 侧在 12 个独立 Nano 会话中各跑完 1000 条记录，共 12,000 次检查，0 mismatch（`nano12/verification.json`）。
- Nano：12 道冻结题 token 逐个与 golden 比较，12/12 完全一致；天气会话 tokens 为 `67,69,84,97,90,56,71,51,82,8,4`（`nano12/result.json`）。
- 数值契约：INT8 输入、INT32 累加、Q5.11 分数差、Q1.15 指数、BF16-RNE 输出；requantization 为先 RNE 再饱和到 INT8（`SPEC.json` `numeric`）。
- 当前最终状态（2026-12-18 v2final）：上述为 RTL 行为证据；v2final routed-gate 已通过 weather 1000/1000 records 与 q00..q11 12/12 sessions（`fullsoc/nanosw10_uarthack_verilator_summary.json`、`fullsoc/nanosw10_uarthack_nano12_routed_summary.json`），门级功能证据完整；routed raw cycles 为 latency-changed，仅作功能/延迟感知比较。

## B4.1 一图一论点（报告组织约定）

每张/每表只服务一个论点：例如 B1 逻辑努力表只说明手算与 STA 的逐级偏差；B1 Elmore 表只说明长连线 RC 估算误差；B3 时序方程只证明 slack 与 STA 报告一致；D.1 表只说明三个算子各自的周期收益。不使用无结论的截图。

## B4.2 口径不混

- 硬件周期 ÷ 100 MHz 得到硬件时间；仿真 wall-clock（如 Verilator/OpenROAD 运行时间）单独写，且不作为硬件性能。
- 10 ns top 与 12 ns fullsoc 分开：前者是 CPU top 100 MHz 签核，后者是 full SoC 物理/GDS 结果；不拿 12 ns fullsoc 冒充 10 ns 重新签核。
- RTL boundary replay 与 routed gate replay 分开命名，不把前者写成后者。

## B4.3 来源与未完成

- 引用/来源：baseline 包 `student-mini-v1-cpu-gpu`、candidate `sources/experiments/p3-opt/candidate_nano_sw`、旧候选 `candidate`/`candidate_cfu`/`nano-gain`；外部工具：OpenROAD/ORFS、OpenSTA、Verilator、KLayout、OpenRAM。
- 哪些是包自带、哪些新改：baseline 数据/物理/功耗/释放文件不改；`candidate_nano_sw` 新增固件/ROM、25 bank 重硬化、top 重布线、RTL/power/物理证据；本补充目录新增手算/消融/报告。
- 未完成（最终）：A3.2 √5 开放问题答非所问（0/1；v2 RTL 原始日志已随包提供于 `logs/open_q_sqrt5_v2_rtl_console.log`、`measurements/a3_sqrt5_open_question_rtl.json`，回答仍为天气模板 tokens）；A4.1 一键复现脚本/Docker 可一次完成证据校验、C.1 host 实验与 v2 RTL 重放（实测日志 `logs/one_click_repro.log`）；CPU 25 bank/top 物理重建另提供一键入口 `scripts/rebuild_candidate_nano_sw_physical.sh`（`check`/`bootstrap`/`rebuild`/`all`，打包 25 bank 源与 top 配置/脚本，`check` 已实跑 PASS，完整重建仍需 pinned ORFS/OpenROAD/OpenRAM/PDK/KLayout 外部工具，由 `bootstrap` 提示/安装依赖）；GPU 离线 workspace bundle 已随包交付并接入 `reproduce_latest.sh --full`；B2.1 原主改动历史事前预测缺失（已用两个预注册补充实验补证；时间线/来源/不倒填披露与 git 提交先后校验见 `measurements/b2_chronology_and_provenance.md`、`scripts/verify_preregistration_chronology.py`）。v2final routed gate、10 ns top 签核、D.5 30-window v2final power 均已完成；routed raw cycles 为 latency-changed，非性能口径。

## C1 原理理解

- P1 稀疏注意力：Top-K 索引 + 分页 KV + 在线 softmax；P2 分段注意力：split-KV 后按 `m=max(m_i)`、`l=sum exp(m_i-m) l_i` 合并，split ∈ {1,2,4}；P3 W8A8 MoE SwiGLU：`down(SiLU(gate·x) ⊙ up·x)`，gate/up 投影融合，INT8×INT8→INT32 累加，Q5.11/Q1.15/FP32 scale，RNE 饱和 INT8，输出 BF16-RNE。依据：`SPEC.json`、`vpath/*.c`。
- 数值流：输入 INT8 → INT32 点积 → score_delta(Q5.11)/exp(Q1.15)/FP32 scale → RNE→INT8 → BF16-RNE。候选不改数值合同：`SPEC.json` `numeric` + `results.json` 的 1000/1000 位精确检查。
- CPU vs GPU：CPU 为 VexRiscv RV32IM 标量流水线、4 KiB I/D cache、程序在 25 个片上 ROM bank；GPU 为 Vortex 1c2w4t SIMT。当前候选只改 CPU 固件/ROM，不改 CPU core/ISA/cache；因此 P1/P2 也因共享 `operator_scalar.c` 的 Q5.11 shift 受益，P3/Nano 受益更大。
- 配置边界推断：`student_mini_scalar.c` 的 16×16 特化要求 hidden/intermediate=16、rows≤2、expert<2，ROM 容量 12,800 words，candidate 12,428 words（余 372 words）；实测把这些字段改到边界外（P3 hidden/intermediate=32、rows=3、expert=2；P1/P2 page_size=2、k=5、rows=3、n=9、split=3 等）会返回 `BAD_DESCRIPTOR`/`BAD_LENGTH`/`NUMERIC_ERROR`，见 `measurements/c1_experiments/c1_experiment_summary.md`、`c1_experiment_results.json`（host-only，不是 RTL 证据）。
- 格式对照实验（host-only 实测验证）：把输出 BF16 从 RNE 改为截断后，1000 条 delivered 输入中有 **543 条记录、3248 个输出值**改变（P1/P2/P3 = 160/193/190），说明 BF16 RNE 在交付测试集上是敏感边界；相反 Q5.11/Q22 的截断或 half-up 变体在交付 1000 条上恰好 0 条改变（scale 分布未落在这些舍入边界），说明格式改动是否可观察取决于数值分布。
- 预注册验证 round 2（2026-12-18 12:22:42 先预测、提交 `28a53b0`，随后运行）：把 `course_bf16_rne_bits()` 从 RNE 改为固定 half-up（`lower >= 0x8000u` 就进位）。预注册用均匀尾数模型预测 12320 个输出值中差异期望仅 `12320/131072≈0.094`、大概率 0 个；同时预测 5 条定向 tie 单元测试结果。实测：5 条单元测试全部命中；但交付 1000 条中有 **196 条记录、592 个输出值**改变（P1/P2/P3 记录数 20/2/174），定量预测被证伪。偏差原因：固定点/INT8 加权平均与 power-of-two scale 生成大量精确 BF16 tie（低位恰好 0x8000），均匀尾数假设失效；这既验证了规则差异（单元测试），也说清了适用范围（格式差异是否可见由数值分布决定）。详见 `measurements/c1_experiments/c1_preregistration_round2.md`、`c1_experiment_summary.md` §3、`c1_experiment_results.json`（host-only，不进入 A2/D.1–D.5 目标执行指标）。

## C2 瓶颈

- 基线均值周期：P1 24,506.2、P2 40,836.5、P3 77,619.5；候选（v2 最终）：P1 22,074.7、P2 36,707.9、P3 45,167.4（`results.json`）。
- 合计 1000 题周期从 47,585,882 降到 34,670,586（−12,915,296 cycles，−27.14%）。其中 P3 贡献约 10.71M cycles（330×(77,619.5−45,167.4)=10.71M），占总降幅约 82.9%，说明 P3 计算是主要瓶颈；P1/P2 合计约 2.20M cycles。
- 访存流量：ibus 15,287,872→8,076,832 bytes（−47.17%），dbus 7,344,766→6,793,190（−7.51%），说明取指/代码布局是重要辅助瓶颈；P3 循环代码缩短与 `--gc-sections` 使指令流量大幅下降。
- 关键路径（静态时序，v2final 当前对象）：10 ns top 最差 setup 为 `data_mem_quad0.0.0.storage → VexRiscv.dBusWishbone_DAT_MISO_regNext[19]`，slack **+0.759638 ns**（12.94−12.18，其中数据路径 4.73 ns、连线 0.88 ns）；最差 hold slack **+0.254039 ns**（3.14−2.89）；DRC 0 / antenna 0（`logs/nanosw_v2final_6_finish.rpt`、`measurements/b3_timing_equations.md`、`physical/top_physical_results.json`）。关键路径位于 SRAM 读出到数据总线/DFI 输出，不在 P3 组合计算内部；旧 10 ns/12 ns 路径（+0.290/+0.202 等）仅为历史附录。
- 消融进一步验证瓶颈归因（`measurements/d3_ablation.md`、`measurements/d3_ablation_results_v2.json`）：`p3_only` 中 P3 仍为 52,400.78 cycles（1.481×），说明 P3 周期主要来自 P3 scalar/operator 源码；`nano_only` 中 P3 回到 79,956.12（比 baseline 慢约 3.0%），而 Nano E2E 达到 9,218,161（−26.73%），说明 Nano 会话瓶颈在 Nano expert 与编译/布局而非 P3 单算子；`flags_off` Nano 13,057,905（比 baseline 慢 +3.78%），说明编译选项/code layout 对会话耗时影响很大；`baseline_flags_on` Nano 10,911,729（−13.27%）但 P3 为 89,366.72（比 baseline 慢 +15.1%），说明源码 × flags/布局存在强交互。
- 由此预测：继续减少 P3 软件周期会继续降低 P1/P2/P3 总周期；整会话收益小于算子收益（P3 算子 −41.8% vs Nano E2E −24.25%），因为会话还包含 P1/P2、RMSNorm、LM head、路由和运行开销；而 `nano_only` 比完整 candidate 快约 3.3% 说明代码布局/取指对 Nano 仍有可见影响。该方向与实测一致；原主改动历史预测记录缺失（B2.1），已用 2026-12-16 预注册 `baseline_flags_on` 实验补充见 `measurements/b2_prediction_new_experiment.md`。
- **C.2 预注册预测验证（2026-12-18，提交 `8a398d8`，先预测后构建/运行）**：`measurements/c2_experiments/c2_preregistration.md` 基于 P3 循环迭代瓶颈模型预测，把 P3 scalar 编译开关从 `-DP3_UNROLL=1 -DP3_SPLIT_GATE_UP=1` 改为 `-DP3_UNROLL=2 -DP3_SPLIT_GATE_UP=0` 后：P3 动态指令减少 9.5~13.3%、P3 mean cycles 从 45,167.45 降到 41,600~43,000（中心 42,300）、P1/P2 基本不变、Nano E2E 约降到 9,495,000。RTL 实测（同 v2 binary/q06 输入）：P3 instructions 26,395.8→**23,416.3（−11.29%，命中）**，P3 cycles 45,167.45→**41,516.96（−8.08%，略优于范围上限，点误差 −1.85%）**；但 P1/P2 分别降到 21,383.87（−3.13%）/35,046.69（−4.53%）——源码未变、指令数几乎不变，属 BIOS 布局/I-cache 效益，未被瓶颈模型预测；Nano E2E 9,538,585（+0.086%）而非下降，原因是 Nano 走独立 `student_mini_native_nano.c` 对象（flags 未变），预注册的“Nano 共享被改 P3 kernel”前提错误。1000/1000 payload 与 11/11 tokens 全部一致。结论：P3 主瓶颈模型成立，偏差有数据支持的布局/对象归属解释，并界定模型适用范围。详见 `measurements/c2_experiments/c2_experiment_results.json`、`c2_experiment_summary.md`、`logs/c2_fused_u2_console.log`（辅助实验，不改 v2final 发布证据）。

## C3 实验设计

- 控制变量：基线/候选使用相同 input SHA、相同 seeds（1..10）、相同 100 MHz（功耗/顶层）/12 ns（fullsoc 单独标注）、相同冻结模型；候选只替换 firmware/ROM 与重布线，不改 core/ISA/cache。
- 消融/对照素材：
  - `nano-gain` 中多组变体（保持相同 image/inputs/RTL replay）：compact unroll+P3 split 12,976,863 cycles（+3.14%）、candidate scalar/operator+baseline Nano 13,368,849（+6.25%）、baseline scalar+operator+candidate Nano 13,391,902（+6.44%）等，说明单独微调 Nano/编译器不能解释负结果。
  - 方案对比（B2.3）覆盖软件 P3 `candidate`、CFU `candidate_cfu`、当前 `candidate_nano_sw`、负结果 `nano-gain`，避免把单一路线收益当成普适结论。
- 替代解释检查：旧 fullsoc routed gate 失败经 2×2 消融证明来自 `sram_wrap` 两处接线 bug（非 P3 优化逻辑，也不是同步存储本质不匹配）；修正后 mapped 诊断网表与 v2final 规范 10 ns routed-gate（weather 1000/1000 + q00..q11 12/12）均 PASS，排除了“RTL 收益不适用于门级”的解释。旧 flopmap（226 records）、async bank+flop cache（149 records）与 trace harness OOM 作为历史失败对照保留在 `fullsoc_physical_results.json`。
- 测量边界：annotation 98.6267%；OpenRAM internal power 排除；功率窗口统计含 instrumentation 93/94/96 cycles；门级零延迟；RTL boundary replay 与 routed gate 明确分开；B1 手算模型用 SPEF/STA 验证边界见 B1.4。

## C4 反思与迁移

- 手算模型失效点（有数据，v2final 当前对象）：逻辑努力模型未计入连线电容，v2final 10 ns 关键路径 11 级手算 3.84 ns vs STA 数据路径 4.73 ns（-18.8%），其中 net16026 单网连线 0.64 ns（R=2922.081 Ω, C=0.442586 pF）；Elmore 分布 RC 近似 0.9213 vs STA 连线 0.88 ns（+4.7%），net19678 偏差 +26.6%；αCV²f 线电容估算 8.891 mW 仅占 switching 42.84 mW 的 20.75%，因为忽略 clock/sequential internal（Sequential internal 76.0 mW，Clock 总 85.1 mW / switching 37.7 mW）。依据：`measurements/b1_handcalc.md`、`b1_v2final_summary.json`、`logs/nanosw_v2final_6_finish.rpt`。旧 10ns/12ns 数值（3.59 vs 4.68 等）为历史附录。
- 失败反思（2026-12-17 更正，2026-12-18 v2final 闭环）：旧 fullsoc routed gate 失败根因是 ad-hoc `sram_wrap` 两处接线 bug（截断 `wdata`、寄存后的读地址），而非 P3 优化逻辑，也不是同步 SRAM 宏本质不匹配；修正后通用 mapped 网表全量回放 PASS（非 routed），规范 10 ns v2final routed-gate weather 1000/1000 + q00..q11 12/12 sessions 已 PASS。原“必须改同步存储 RTL”的结论撤销。
- 预测模型边界（C.2 预注册实验，2026-12-18）：P3 kernel 的动态指令/循环模型能预测被改对象自身的收益（P3 指令 −11.29%、cycles −8.08%，预注册命中）；但 P1/P2 因 BIOS 代码布局/I-cache 额外下降 3~5%、Nano 因走独立 `student_mini_native_nano.c` 对象而非被改 kernel 反而 +0.086%。说明周期模型只在“被改对象实际执行路径 + 固定布局”内成立；跨对象/换布局时必须分别建模或重新测量。
- 迁移预测（可验证）：
  1. 若换到互连 RC 更高/驱动更弱的工艺，SPEF 连线延时占比会从当前 0.88/4.73 ns（约 18.6%）上升，B1 逻辑努力模型低估会加剧；验证方法：用同网表抽取新工艺 SPEF 重新跑 STA，比较连线延时占比。
  2. 若把 I-cache 增大到显著大于当前 4 KiB，候选的 ibus 收益应缩小（因为当前 −47.17% ibus 很大程度来自取指路径/代码布局）；验证方法：同一 firmware 在不同 I-cache 配置的 RTL 复现，比较 ibus bytes 与 P1/P2/P3 cycles。
  3. 若把存储映射改为显式同步读流水且保持功能等价，cycles 会增加，当前 RTL 的 −41.8% P3/−24.25% Nano 不能直接沿用，必须重测；验证方法：同步化后同样 1000 records + 12 Nano sessions 重跑（当前尚未完成，标记为待验证）。

## [HISTORICAL] C2/C4/B3.2/D.5 新 10×10 routed flopmap top 补充（2026-12-15）

> **HISTORICAL（不参与当前 v2final 评分证据）**：以下数字只对应已废弃的 2026-12-15 历史对象 `boundary-10/6_final.v`（1 MHz，flopmap），包括 +344.74 ns setup、hold 0.00（VIOLATED）、antenna 36,768 pin violations、18.2 mW vectorless 等；不覆盖当前 v2final 10 ns CPU top / 25 v2final registered banks 的最终签核结果（setup +0.759638 ns / hold +0.254039 ns / DRC 0 / antenna 0 / power P1/P2/P3 184.662/186.218/177.363 mW）。

以下数字只对应新路由对象 `boundary-10/6_final.v`（1 MHz，flopmap），
不覆盖上面旧 10 ns CPU top / 旧 12 ns SRAM-macro fullsoc 的已交付结果。

### C2 瓶颈（新 route 静态时序与功耗）

- 最差 setup 路径：`boundary_VexRiscv.dBusWishbone_DAT_MOSI[19]$_DFFE_PP_/Q`
  → `_1212105_` (`nand2_1`) → `_1212321_` (`o21ai_0`)
  → `data_mem_grain14[151][3]$_DFFE_PP_/D`。
  data arrival **641.66 ns**，data required **986.40 ns**，setup slack **+344.74 ns (MET)**。
- 最差 hold 路径：`dataCache_1._zz_ways_0_datasymbol_read[1]` FF →
  `dataCache_1.stageB_dataMux[1]` FF，data arrival **6.85 ns**，required **6.85 ns**，
  hold slack **0.00 ns (VIOLATED)**（`repair_timing` 内部 WNS **-0.001 ns**，1 endpoint）。
- 瓶颈特征：flopmap 未缓冲大扇出树，最差 setup 路径上
  `MOSI[19]` net 挂 2054 sinks、总电容 11.0389 pF、树 Elmore 20.3746 ns；
  输出 `build_soc_coursesimsoc_data_port_dat_w[115]` 挂 512 sinks、3.39971 pF、
  树 Elmore 20.8992 ns（STA endpoint net 35.01 ns）。setup 余量大不代表签核通过：
  hold/antenna/PSM/`6_final.sdc` 仍未闭合。
- 新 route 只有 1 MHz vectorless `report_power`：total **18.2 mW**
  （Sequential 9.99 / Clock 8.08 / Comb 0.123 / Macro 0 mW）。
  全设计 SPEF：464,318 nets，总电容 14,093.621947 pF；按总电容的 αCV²f 系数为
  45.6633 mW·α（报告 total 反推均匀等效 α≈0.3986），但这不是 workload SAIF。
- 证据：`measurements/routed10_b1_handcalc.md`、
  `measurements/routed10_b3_timing_equations.md`、
  `measurements/routed10_physical_status.md`、`measurements/routed10_power_summary.json`。

### C4 反思与迁移（新 route 数据支持的失效点）

- 逻辑努力模型在新 flopmap top 上偏差更极端：两级组合段手算 4.565 ns / 522.355 ns
  vs STA 合并段 74.10 ns / 452.82 ns（**-93.8% / +15.4%**）。原因是模型没有建模
  2054-sink/512-sink 未缓冲树的慢 input slew 与分布式 RC；不能把旧 10 ns 的
  -23.3% 偏差直接当成本设计的偏差范围。
- 朴素 `R_sum*C_total/2` 对 `MOSI[19]` 给出 659.152 ns，而按 SPEF 树遍历的 Elmore
  只有 20.3746 ns（高估 **32.4×**）；多分支网必须按树计算而不是把 ΣR 当串联电阻。
- 对 `dat_w[115]`，树 Elmore 20.8992 ns 相对 STA endpoint net 35.01 ns 低 **40.3%**，
  说明半耦合接地近似仍会漏掉 Miller/攻击线与 STA 波形整形；需要保留“模型偏差+
  数据支持原因”而不只是给一个标量。
- 物理签核反思：即使 `DRC 0` 且 setup +344.74 ns，hold 0.00 (VIOLATED)、
  antenna 36,768 pin violations、`PSM-0069 bank_24/VDD`、缺少 `6_final.sdc`
  仍会阻断 `PROMOTE`；签核必须逐项闭合，不能用 setup 余量替代。

### B3.2 / D.5 条件与功耗口径

- 新 route 功耗条件：**1 MHz（1000 ns）**、sky130hd tt 25 °C、1.8 V、**vectorless**；
  暂无新 route 的 30-seed workload SAIF、因此暂无新 route 的 workload energy (D.5)
  实测，不能把旧 10 ns top 的 178.027 mW / 100 MHz 30-seed 数据写成新 route 数据。
- 旧 10 ns top / 旧 12 ns fullsoc 的 30-seed workload power/energy 证据仍保留在
  `power_activity_results.json`、`measurements/b3_timing_equations.md`，
  并继续只适用于旧对象。
- 新 route 的正确性证据仍以后台 routed gate 1000 条回放完成并验证为准；
  完成前 `candidate_gate_1000=false`，`HOLD` 不变。

### 新 route 物理指标补充（2026-12-15）

- `5_2_route.json`：detailed route 第 11 轮 DRC 0；signal+special nets 464,468+2；wirelength metric **82,253,349**；vias **4,964,338**（singlecut）；antenna violating **11,025 nets / 36,768 pins**。
- `4_1_cts.json`：CTS hold buffers **1,636**；utilization before DPL **17.37%**；CTS estimated wirelength 61,710,200，detailed route 后 82,253,349。
- `6_report.log`：`PSM-0038` **400** 条（met4 未连接 VDD shape）+ `PSM-0039` **25** 条（`bank_00/VDD`…`bank_24/VDD` 全部未连接），最终 `PSM-0069 Check connectivity failed on VDD`；`6_final.sdc` 未生成。

### Hold ECO 副本补充（2026-12-15）

- 原 `6_final.*` 签核对象 hold 仍为 0.00 ns (VIOLATED)。在 `5_2_route.odb` 副本上
  `repair_timing -hold` 插入 1 个 hold buffer 后，`hold_after.rpt` 最差 min slack =
  **+0.08 ns (MET)**，输出 `/home/qunqing/routed10_eco/5_2_route_hold.odb`
  （SHA `966d622c...`）。
- 尚未重新 detailed route / 提取 SPEF / 生成 GDS / 重跑 6_report，因此只是 ECO 预研
  证据，不能作为最终签核 PASS；PSM 25 个 bank VDD 未连接 + 400 个 VDD shape 未连接、
  antenna、`6_final.sdc` 仍 open。详见 `measurements/routed10_eco_status.md`。

