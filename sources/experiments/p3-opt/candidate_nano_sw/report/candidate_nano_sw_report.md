# CPU P3 + Nano 软件候选最终报告（candidate_nano_sw，第一阶段收尾稿）

> 状态：`HOLD`（旧 12 ns fullsoc/10 ns CPU top 物理实现完成；RTL/Nano12 证据已 rebind 到 v2 UART-IRQ workaround BIOS：1000/1000 + 12/12 Nano；旧 fullsoc 网表因 ad-hoc `sram_wrap` 接线 bug 失败，修正后通用 mapped 网表全量回放 PASS；规范 10 ns `nanosw` routed top 物理 PASS，routed gate 回放尚未完成）。
> 数据基线：`sources/experiments/p3-opt/candidate_nano_sw`（release id `cpu-p3-nano-sw`）。
> 本报告不使用 Desktop `report.html` 的 C1 `cpu-p3-cfu-w8a8` 数据。
> **2026-12-15 当前状态补充见 `STATUS_ADDENDUM.md`；新 10×10 routed top 的 STA/签核缺口与后台回放进度以该文件为准。**

## 1. 版本与改动

- 基线：冻结的 VexRiscv_Full_4k + baseline firmware；CPU core/ISA/cache 未改。
- 候选：`sources/experiments/p3-opt/candidate_nano_sw`
  - P3 scalar：fused gate/up GEMV、16×16 specialization、Q5.11 shift、Q22 requant；
  - Nano expert：full 16×16 fused / 4× unrolled expert + compact Q22；
  - 编译选项：Nano object `-O2`；BIOS `-ffunction-sections -fdata-sections -Wl,--gc-sections`；
  - 25 个 ROM bank 重新硬化；CPU top 因 bank pin 位置变化重布线；
  - ROM：baseline 12,558 words → candidate **12,428 words**（v2 UART-IRQ workaround BIOS）；容量 12,800 words，余 **372 words**；
  - 候选 BIOS SHA-256：`ef145c322992841fbe628b5b5ee15f4f131975bb32509f415bd96b6583d87502`（v2）；旧 v1 BIOS `45157020...` 仅作历史对照，其 RTL/Nano12 transcript 已被 v2 取代（见 `measurements/firmware_version_binding.md`、`firmware_workaround/rtl_v2_rebind.json`）。

## 2. 关键结果摘要

### 2.1 正确性

- 1000/1000 delivered records；12 个独立 Nano 会话各跑完 1000 条记录，共 12,000 次检查，0 mismatch；12/12 冻结 Nano 题 token-exact。
- 证据：`nano12/result.json`、`nano12/verification.json`、`nano12/qNN-console.log`。
- 数值契约：INT8 输入、INT32 累加、Q5.11 score_delta、Q1.15 exp、FP32 scale、RNE 后饱和 INT8、BF16-RNE 输出（`SPEC.json` `numeric`）。

### 2.2 算子周期（RTL，1000 题均值）

| Operator | Baseline mean cycles | Candidate mean cycles | Speedup | Reduction |
|---|---:|---:|---:|---:|
| P1 | 24,506.2 | 22,074.7 | 1.1101× | −9.9% |
| P2 | 40,836.5 | 36,707.9 | 1.1125× | −10.1% |
| P3 | 77,619.5 | 45,167.4 | 1.7185× | −41.8% |
| 几何平均 | | | **1.2851× (+28.51%)** | |

（v2 RTL 实测；逐题几何平均 1.2769× / +27.69%。）

来源：`results.json`、`measurements/d3_ablation_results.json`。

### 2.3 NanoChat（P3 主指标：完整会话 E2E）

- baseline 12,581,881 cycles → candidate **9,530,424 cycles**（**−24.25%**；125.819 → 95.304 ms @100 MHz）
- 同会话 RTL baseline 12,077,850 → 9,530,424（−21.09%）
- P1 first token 4,088,885 → 3,118,971（−23.72%）；P2 decode 798,872.2 → 641,119.9（−19.75%）
- 12/12 tokens 与 golden 一致：`67,69,84,97,90,56,71,51,82,8,4`

### 2.4 物理与功耗

- 10 ns top（CPU cut）：setup +0.290046 ns，hold +0.202292 ns，DRC 0，antenna 0，面积 8,937,580 µm²（+0.25% vs baseline 8,915,120），GDS 400,973,334 bytes
- 12 ns fullsoc：setup +0.071342 ns，hold +0.345554 ns，TNS 0，DRC 0，antenna 0，GDS 443,907,878 bytes（12 SRAM macros + 25 ROM banks，bank GDS 全包含）
- 25 banks：DRC 0、antenna 0，全 12,800 words 功能 sweep 0 mismatch
- 30-seed routed-top activity power：P1 178.020 mW、P2 178.017 mW、P3 178.027 mW（相对 baseline P3 −3.26%）；annotation min 98.7445%；OpenRAM internal power 排除
- 10 ns top `6_finish.rpt` vectorless power：Sequential 76.8 mW、Combinational 6.74 mW、Clock 84.7 mW，stdcell 合计 168.24 mW（Macro internal 9.69e8 W 无表征，排除）

### 2.5 当前阻塞（不可写成已通过）

- `release-entry.json`：`status=HOLD`，`candidate_gate_1000=false`，`promote=false`
- 旧 fullsoc routed gate 功能回放：FAIL，observed UART bytes = 0，expected first UART cycle = 4150。**2026-12-17 根因更正**：失败来自 `full_soc_banked5.v` / `mapped5_merged.v` 中 ad-hoc `sram_wrap` 两处接线错误（`wdata` 被截断为低 8 位；SRAM 读地址误用已寄存的 `sram_adr0[9:0]` 多一拍），并非同步 SRAM 宏本质上不能做门级功能验证（见 `measurements/mapped5_fixed_gate_replay.md`）
- 修正后通用 mapped 网表 `mapped5_fixed.v` 全量回放 **PASS**：134,101,816 cycles、`mismatches=0`、1000/1000 `STUDENT_CPU` records、0 record mismatch、11/11 weather Nano tokens 一致（`fullsoc/mapped5_fixed_replay_summary.json`）。这是 mapping-level gate 证据，`is_routed_gate=false`，不是 routed 签核 PASS
- 之前的 `gate_1000 PASS` 已由 `CORRECTION.md` 更正为 RTL boundary replay，不是 routed gate；`fullsoc_physical_results.json` 明确状态 `PHYSICAL_PASS_ROUTED_GATE_FUNCTIONAL_FAIL`（并含 2026-12-17 更正块）
- 100 MHz 最终签核对象：规范 10 ns `nanosw` routed top（`6_final.v` SHA-256 `e7853cb0...`，26 万+ stdcells、12 macros、25 banks），`physical/top_physical_results.json` PASS：setup +0.290046 ns、hold +0.202292 ns、Fmax 102.987 MHz、DRC 0、antenna 0。其 routed gate 回放构建/运行在 `/mnt/e/sram_routed_trace_replay/obj_nanosw10` 进行中，尚未完成
- 旧 1 MHz `boundary-10` flopmap full-SoC 与 ECO routed gate 回放仍在并行保留运行（未触碰）；完成前不能写成 routed PASS（详见 `STATUS_ADDENDUM.md`）

## 3. A 合规与可复现

- **A1 SPEC**：类型/范围/舍入/版本绑定遵循 `SPEC.json`；候选不改数值合同和 CPU core/ISA。A1.4 的硬件/模型/测试集/工具链版本与 SHA 已汇总到 `version_binding.json` / `VERSION_BINDING.md`；A1.2/A1.3 的 1000 条基线与场景覆盖见 `report/measurements/a1_cpu_case_coverage.json`。
- **A2**：RTL 1000/1000（v2 BIOS 重跑，0 payload mismatch）；已从 v2 `nano12/q00-console.log` 提取 candidate RTL 1000 题逐题记录 `cpu_records_candidate.jsonl`（0 payload mismatch；与 baseline `data/records/cpu.jsonl` 对齐，见 `cpu_records_candidate_summary.json` / `report/measurements/a1_cpu_case_coverage.json`）。**baseline-routed** 逐题记录已从保留的 delivered routed top + 25 delivered routed banks live-SDRAM 回放日志提取：`cpu_records_baseline_routed.jsonl`（1000 条、0 payload mismatch、11 tokens exact、`fullsoc/baseline_routed_gate_run.log`，见 `measurements/a2_baseline_routed_evidence.md`）。修正后通用 mapped 网表全量回放 PASS（mapping-level 诊断，非 routed）；**candidate-routed** 规范 10 ns `nanosw` routed top 的 independent-memory 回放尚在进行；四格中 baseline RTL / candidate RTL / baseline routed 已齐，candidate routed 完成后补齐。
- **A3 Nano**：
  - A3.1 12 冻结题 token 一致：1/1
  - A3.2 开放问题：√5 在 v2 回答“我无法获知实时天气”答非所问，v2 仍如实按 0/1；另设**单独 v3 运行时诚实拒答原型**（`v3_runtime_honesty/`、`measurements/a3_v3_runtime_honesty.md`）：对含 UNK 的 OOV prompt（√5 的“根/号/5”）由运行时 guard 输出“我无法计算。”，仅把 0/1 答非所问转为诚实能力边界回答，不声称冻结模型会算 √5，也不改 v2 BIOS/ROM/证据。
  - A3.3 不编造：回答未编造事实（1/1）
  - A3.4 讲清原因：已写入词表/训练域/参数量原因（1/1）；依据 `data/nano/model-card.json`（11,344 参数、1 层、hidden=16、vocab=256、context=32）的解释见 `measurements/a3_nano_interpretation.md`
  - A3.5 真实执行：v2 RTL 1000/1000 与 12/12 Nano 复现；规范 10 ns routed top 的 weather 1000-record/11-token routed-gate 回放已 **PASS**（`fullsoc/nanosw10_uarthack_verilator_summary.json`：0 mismatch、11/11 tokens，latency-aware、raw counters 不声称等价）；12 个 per-question routed token 会话正在后台运行（v2 BIOS + reconstructed registered gate banks），完成前 12/12 routed 证据仍按缺口记
- **A4 复现**：
  - `scripts/verify_candidate_numbers.py`：21/21 数字一致性检查通过
  - `scripts/verify_all.py`：统一校验入口（数字 + 消融 + 证据索引）
  - `scripts/reproduce_candidate_nano_sw.sh`：校验入口与完整重建命令清单（完整重建依赖外部 LiteX/VexRiscv/ORFS/OpenRAM 环境；无法声称全自动从零安装）
  - `evidence_index.json`：核心文件 + 报告/测量/脚本/关键日志的路径与 SHA-256

## 4. B 报告

> 口径提醒：以下 B1/B3 数字对**旧 10 ns CPU top / 旧 12 ns SRAM fullsoc**成立；它们不是新 10×10 flopmap routed top 的签核数字。新 route 的独立 STA 为 setup +344.74 ns、hold 0.00 VIOLATED（1 MHz），且最终 `6_report` 尚未通过；在报告定稿前必须把两套硬件分开，或按新 route 重写 B1/B3/C2/D.5。详见 `STATUS_ADDENDUM.md`。

### B1 模型与仿真对照（详见 `measurements/b1_handcalc.md`）

- **B1.1 逻辑努力逐级 vs STA**：10 ns top 最差 setup 路径 `data_mem_quad0.0.0.storage -> VexRiscv.dBusWishbone_DAT_MISO_regNext[22]`（slack +0.29 ns），extract 12 级数据路径；STA 单元延时合计 3.59 ns，手算按 τ=0.0088 ns 校准逐级匹配；完整数据路径 4.68 ns，手算未计连线 1.09 ns，整体低估 23.3%。数据表：`measurements/b1_logic_effort_vs_sta.csv`。
- **B1.2 Elmore vs SPEF**：`measurements/b1_elmore_vs_spef.csv`
  - 10 ns top：Elmore 合计 1.24 ns vs STA 连线延时 1.09 ns（+13.8%）；net19540 R=3058.849 Ω，C=0.457188 pF，R*C/2=0.6992 ns vs STA 0.63 ns（+11.0%）
  - 12 ns fullsoc：0.419 vs 0.51 ns（−17.8%）
- **B1.3 αCV²f vs 功耗报告**：`measurements/b1_power_alpha_cv2f_data.csv`
  - SPEF wire cap 总计 1120.47 pF（59142 nets）
  - P1 seed1：total_toggles=124,810,176，total_pins=417,140，cycles=12,938 → α=0.023126 toggles/pin/cycle
  - 手算 P=αCV²f=0.023126×1120.47e-12×1.8²×1e8=8.40 mW；报告 switching=43.28 mW，总动态 stdcell=168.24 mW
  - 偏差原因：Clock switching 38.0 mW 未被平均翻转率计入，Sequential internal 76.0 mW 不在线电容项内
  - 口径对照：vectorless top 168.24 mW vs workload top 169.75 mW（+0.9%）
- **B1.4 偏差解释**：见 `measurements/b1_handcalc.md` 偏差表（含百分比、原因、SPEF/STA/功耗数据）

### B2 设计取舍与预测（详见 `measurements/b2_tradeoffs.md`、`b2_predictions.md`）

- **B2.1 先预测**：原主改动的事前预测记录缺失，不编造；现有**两个**先预测后实测的预注册补充实验：(1) 2026-12-16 `baseline_flags_on`（预测 P1≈24,916.8 / P2≈41,284.5 / P3≈64,493.3 / Nano≈9,054,600），(2) 2026-12-17 09:05 提交 `3afbbf4` 的 v2 消融/功耗实验（预测 v2 相对 v1 偏移及各变体均值；预测文件 SHA 已记录），见 `measurements/b2_prediction_new_experiment.md`、`measurements/b2_v2_preregistration.md`。
- **B2.2 再验证**：实验 1 实测 P1 19,845.60 / P2 33,804.77 / P3 89,352.40 / Nano 10,911,211（v1），误差 −20.4% / −18.1% / +38.5% / +20.5%，表明源码 × flags/布局强交互；实验 2 的 v2 D.3 实测误差最大 0.175%（但严格 ±2 cycles/±500 cycles 区间在部分变体被证伪，说明 BIOS 时序偏移与代码布局也交互），payload/tokens 全一致，见 `measurements/b2_v2_prediction_results.md`。
- **B2.3 取舍**：仓库内真实方案对比表（`candidate` / `candidate_cfu` / `candidate_nano_sw` / `nano-gain`，不使用 C1 的 E2/F2/F1）：
  - `candidate`：Nano 130.058 ms（比 baseline 慢 +3.37%），Nano 不达标；
  - `candidate_cfu`：RTL 算子 +44.66% / Nano −30.54%，但物理/门级/功耗未做；
  - `candidate_nano_sw`：算子 +28.51% / Nano −24.25%，物理完成；旧 fullsoc routed gate FAIL，规范 10 ns routed gate（v2）验证中；
  - `nano-gain` 负结果：最好仍 +3.14% 慢。

### B3 条件与正确性

- **B3.1 时序方程**（详见 `measurements/b3_timing_equations.md`）：
  - 10 ns top setup：arrival 12.43 ns，required 12.72 ns → +0.29 ns（JSON +0.290046）
  - 10 ns top hold：arrival 2.96 ns，required 2.76 ns → +0.20 ns（JSON +0.202292）
  - 12 ns fullsoc setup：arrival 11.43 ns，required 11.50 ns → +0.07 ns（JSON +0.071342）
  - 12 ns fullsoc hold：arrival 3.57 ns，required 3.22 ns → +0.35 ns（JSON +0.345554）
- **B3.2 测试条件**：sky130hd tt，25 °C，1.8 V，100 MHz；activity 窗口 = 30 个 P1/P2/P3 traffic-counter 窗口，annotation min 98.7445%；fullsoc 另列 12 ns，不当作 10 ns 签核。
- **B3.3 正确性论证**：标准答案 `data/golden/vectors.jsonl`；逐位比较 status/bits/selected/primitive；12 sessions × 1000 records = 12,000 checks，0 mismatch；12/12 Nano tokens 一致；routed gate 仍未通过。

### B4 表达

- **B4.1 一图一论点**：每张表对应单一论点（逻辑努力表→逐级误差；Elmore 表→连线误差；时序方程→slack 一致；消融表→因果归因）。
- **B4.2 口径不混**：硬件周期 ÷100 MHz 与仿真 wall-clock 分开；10 ns top 与 12 ns fullsoc 分开；RTL boundary replay 与 routed gate 分开。
- **B4.3 来源与未完成**：baseline 包、候选目录、外部工具（OpenROAD/OpenSTA/Verilator/KLayout/OpenRAM）已列；未完成 routed gate、10 ns fullsoc 重签核、延迟门级仿真、完整从零安装脚本；原主改动 B2.1 历史预测仍无记录，已用新预注册实验补充（见 `b2_prediction_new_experiment.md`）。

## 5. C 理解（详见 `report_sections_b3_c.md`）

- **C1 原理**：三算子 P1 稀疏注意力 / P2 分段注意力 split-KV 合并 / P3 W8A8 MoE SwiGLU；数值格式链 INT8→INT32→Q5.11/Q1.15/FP32→INT8→BF16；CPU VexRiscv 标量 4 KiB cache vs GPU Vortex 1c2w4t SIMT；候选只改 CPU 固件/ROM，16×16 特化与 ROM 12,800 边界已说明。
- **C2 瓶颈**：P3 贡献总周期降幅约 10.71M / 12.92M = 82.9%；ibus −47.17%，dbus −7.51%；关键路径为 SRAM 读出→DBus/DFI（10 ns slack +0.290，12 ns +0.071）；由此预测更短 P3 循环降低总周期、整会话收益小于算子收益（−24.25% vs −41.8%），与实测一致。
- **C3 实验设计**：同 input/seeds/clock/model；五组消融 + `nano-gain` 负结果对照；测量边界（annotation、OpenRAM internal 排除、窗口 instrumentation 93/94/96 cycles、零延迟门级、RTL/gate 分离）已写；排除“改输入/少跑题/降精度”解释（5 变体 1000 records + 11 tokens 全部一致）。
- **C4 反思与迁移**：手算模型失效点（逻辑努力低估 23.3%、Elmore ±13.8/−17.8%、αCV²f 仅 19.4% switching）有数据；迁移预测 3 条（更高 RC 工艺误差增大、更大 I-cache 削弱 ibus 收益、同步存储适配需重测周期）及验证方法已写。

## 6. D 优化

- **D.1 算子变快**：几何平均 1.2851×（+28.51%，按算子均值）≥5%；已从 v2 `nano12/q00-console.log` 提取 candidate RTL 逐题记录 `cpu_records_candidate.jsonl`（1000 条，0 payload mismatch），逐题几何平均 1.2769×（+27.69%），仍超过 5%；缺的是 baseline-routed / candidate-routed 的逐题门级记录（不改变 RTL 逐题结论，但 D.2 仍需门级）
- **D.2 有效晋升**：`promote=false`、`candidate_gate_1000=false`；修正后通用 mapped 网表全量回放 PASS（非 routed），规范 10 ns `nanosw` routed top 物理 PASS，v2 routed gate 天气 1000 条回放与 12 个 per-question routed 会话仍在运行；旧 1 MHz 10×10 route 仍有 hold/天线/PSM 缺口且与 100 MHz 条件不同 → 0/2（完成规范 10 ns routed gate 回放并更新四格/12 会话后才可改）
- **D.3 说清原因**：已完成逐项关闭消融（`measurements/d3_ablation.md`）：
  - baseline P3 77,619.5 / Nano 12,581,881
  - `full_check`（v2-BIOS 当前消融结果）P3 45,167.45 / Nano 9,530,424（−24.25%）；v1 历史结果（P3 45,167.57 / Nano 9,530,542）保存在 `d3_ablation_results_v1.*` 与旧日志；5 个 v2 变体均 1000/1000 records、0 mismatch、11/11 tokens
  - `p3_only` P3 52,400.78（1.481×）/ Nano 10,575,856（−15.94%）
  - `nano_only` P3 79,956.12（0.971×）/ Nano 9,218,161（−26.73%）
  - `flags_off` P3 58,320.28（1.331×）/ Nano 13,057,905（比 baseline 慢 +3.78%）
  - `baseline_flags_on` P1 19,844.40 / P2 33,804.68 / P3 89,366.72 / Nano 10,911,729（−13.27%，v2 重跑）
  - 结论：P3 收益主要来自 P3 scalar/operator 源码；Nano 收益决定性依赖 Nano expert 源码 + `-O2`/gc-sections flags；full 与 nano_only 的 3.3% 差异说明代码布局取舍；五变体 1000 records + 11 tokens 0 mismatch
- **D.4 小模型变快**：主指标 P3 full session E2E，−24.25%（≥2%）→ 2/2
- **D.5 代价报全**：规范 10 ns `nanosw` 签核对象（routed netlist SHA `e7853cb0...`，SPEF SHA `be4266...`）已有完整 area/power/energy/traffic 证据（`measurements/d5_canonical_nanosw_top.json`，30 条逐 seed 记录在 `power_activity_results.json`）：面积 +0.25%（8,937,580 vs 8,915,120 µm²，bank 面积 −2.69%）、30-seed 平均功耗 P1 178.020 / P2 178.017 / P3 178.027 mW（相对 baseline −1.26/−1.53/−3.26%）、能量 −27.30/−27.76/−40.19%、traffic cycles −27.14% / ibus −47.17% / dbus −7.51%、annotation min 98.7445%（unannotated 1.2555%）；decomposition 已列明 OpenRAM internal power 排除、Nano 能量为基于 P3 power 的估计。旧 10×10 1 MHz route 的 30-seed power 仍需另行重测；规范 10 ns 对象在 D.5 上已齐，仅剩 routed gate 1000 条回放与最终签核

## 7. A4 复现入口

- `scripts/verify_candidate_numbers.py`：21/21 PASS
- `scripts/verify_all.py`：统一校验（含消融与索引）
- `scripts/reproduce_candidate_nano_sw.sh`：校验 + 完整重建清单（需外部 LiteX/VexRiscv/ORFS/OpenRAM 环境）
- 消融回放入口：`scripts/run_ablation_weather.sh <variant>`；汇总：`scripts/summarize_ablation.py`；正确性比较：`scripts/compare_ablation_correctness.py`
- 已知缺口：无法声称“从安装工具到出结果一键自动完成”，当前是环境已存在下可校验/可重建说明；完整重建仍要外部镜像与工具链。

## 8. 证据索引

`evidence_index.json` 记录：candidate 核心文件 24/24 的 SHA/大小、相关构建目录 13/13 体量、参考大文件存在性、报告工作区所有文件与消融日志/BIOS 的 SHA-256。

## 9. 无法补项（如实披露）

- `B2.1` 原主改动无历史预测记录、不编造；两个预注册补充实验（`baseline_flags_on` 与 v2 消融/功耗实验）提供先预测-再验证证据（`measurements/b2_prediction_new_experiment.md`、`b2_v2_preregistration.md`、`b2_v2_prediction_results.md`）。
- `A3.2` √5 在 v2 回答为“我无法获知实时天气”，答非所问，按清单扣分；单独 v3 运行时诚实拒答原型（不改变 v2 证据）可将该 OOV prompt 转为“我无法计算。”，收益仅 0/1→诚实能力边界回答，并非模型获得计算能力（见 `measurements/a3_v3_runtime_honesty.md`）。
- `D.2`/A2 优化后门级：旧 fullsoc routed gate FAIL（ad-hoc `sram_wrap` 接线 bug）；修正后通用 mapped 网表全量回放 PASS（非 routed）；规范 10 ns routed gate v2 回放（weather + q00..q11）尚未完成，需完成后再签核。
- 版本披露：v2 firmware rebind 后，D.3 五个消融变体已全部用 v2 BIOS 重跑并打包（`ablation_v2_*`、`d3_ablation_results_v2.*`），v1 消融日志保留为历史；D.5 power activity 的 v2 trace 已生成、30-window gate replay/power 重跑进行中（原 300×300 bank ODB 覆盖风险见 `measurements/firmware_version_binding.md` 与 `b2_v2_prediction_results.md`）。
- `A4.1` 从零安装的一键全流程受外部工具链/镜像限制，当前提供可校验入口与重建命令；未夸大全自动。
> 新 10×10 route 的 B1/B3 手算与 ECO 预研补充见 `measurements/routed10_b1_handcalc.md`、`measurements/routed10_b3_timing_equations.md`、`measurements/routed10_eco_status.md`。
