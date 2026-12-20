# student-mini-v1 CPU + GPU 最终整合报告（设计与分析）

> 状态：**baseline 保留 + 两个最新候选 PROMOTE**
> - CPU：`sources/experiments/p3-opt/candidate_nano_sw`（candidate `cpu-p3-nano-sw`，**v2final 完整物理闭环**，`PROMOTE`）
> - GPU：`sources/experiments/gpu-p3-opt/candidate_gpu_p3`（candidate `GPU-P3-A1-fast-rne-route-zero`，**official latency-2**，`PROMOTE`）
> - baseline：`history/baseline/release.json`（历史 `PARTIAL_NOT_RELEASED` 描述文件，**不代表当前整合包状态**；baseline 六个算子记录 PASS，相关数据/物理/功耗文件仍在原路径保留）
> - 本报告与 `README.md`、`release.json`、`checklist-evidence.json` 是整合包当前口径的权威文档；各候选目录下的旧历史章节（latency-3、v1canonical、旧 10ns/12ns 等）仅作历史对照，不参与当前结论。
>
> 复现入口：`bash reproduce_latest.sh`（快速分阶段校验可设 `GPU_FULL_CHAIN=0`）；全包校验：`python verify_package.py`。

## 0. 材料与最新结果总览

| 项目 | baseline | CPU 最新候选（v2final） | GPU 最新候选（official latency-2） |
|---|---|---|---|
| 状态 | 六个 baseline PASS（历史描述 `PARTIAL_NOT_RELEASED`） | `PROMOTE` | `PROMOTE` |
| 改动范围 | 交付 baseline | 固件/ROM 与 25 ROM bank + top 的 v2final 物理重建；CPU core RTL/ISA 不变 | device software（fast-RNE + P3 route-zero）；硬件/netlist 不变 |
| 算子 1000 题 | 1000/1000 | RTL 1000/1000；routed 1000/1000；四处全对 | RTL baseline/candidate 各 1000/1000；official latency-2 gate replay 2000/2000 exact |
| D.1 逐题几何平均 | — | **1.276881×（+27.69%）**；辅助口径 1.2851× | **1.257410×（+25.74%）**；辅助算术平均 1.403259× |
| Nano 12 冻结题 | baseline sessions 见 `data/nano/` | RTL 12/12 + v2final routed gate 12/12 token-exact | RTL 12/12 + gate 12/12 token-exact |
| 物理签核 | baseline top+banks / GPU hierarchy 见 `physical/` | v2final setup +0.759638 ns / hold +0.254039 ns / DRC 0 / antenna 0（25 banks DRC 0 / antenna 0） | latency-2 full-chip setup +0.020 ns / hold +0.055 ns / TNS 0 / DRC 0 / antenna 0 |
| 绑定文件 | `history/baseline/release.json` | `sources/experiments/p3-opt/candidate_nano_sw/version_binding.json` | `sources/experiments/gpu-p3-opt/candidate_gpu_p3/version_binding.json` |

关键目录：

- CPU 详细报告：`sources/experiments/p3-opt/candidate_nano_sw/report/candidate_nano_sw_report.md`、`report/report_sections_b3_c.md`、证据索引 `report/evidence_index.json`
- GPU 详细报告：`sources/experiments/gpu-p3-opt/candidate_gpu_p3/report/GPU_REPORT.md`、`report/SIGNOFF.md`、`evidence_manifest.json`
- 新增 v2final 物理对象：`physical/cpu-v2final/top/`、`physical/cpu-v2final/banks/student_mini_cpu_rom_bank_00..24/`（`6_final.v.gz/.spef.gz/.def.gz/.sdc`；哈希见 `physical/cpu-v2final/SHA256SUMS.json`）
- baseline 证据：`data/`、`physical/cpu/`、`physical/gpu/`、`power/`、`evidence-index.json`
- **GPU 基线对象核对（D.1/D.2）**：D.1 主口径使用匹配重跑 RTL 基线 `sources/experiments/gpu-p3-opt/candidate_gpu_p3/evidence/raw/board_baseline/records/`（1000 条，总 164,373,973 cycles，ordinal 0 = 95,699），与候选共用同一 pinned harness，逐题几何平均 **1.257410×（+25.74%）**。交付包内 `data/records/gpu.jsonl` 是更早的基线构建对象（总 179,371,840 cycles，ordinal 0 = 104,582）；若与同一候选板配对，几何平均为 **1.367306×（+36.73%）**，仍高于 5% 门槛但不作为 D.1 主口径。机器可读说明见 `sources/experiments/gpu-p3-opt/candidate_gpu_p3/results.json` 的 `d1_baseline_object_note` 与 `sources/experiments/gpu-p3-opt/candidate_gpu_p3/report/GPU_REPORT.md` §4.3。

---

## A 合规与正确

### A1 遵守 SPEC

- **A1.1 数据类型**：`SPEC.json` 的 `numeric` 合同为 INT8 输入、INT32 点积、Q5.11 分数、Q1.15 指数、BF16 输出。CPU 只改固件/ROM，未改 CPU core RTL/ISA，四格记录对 golden 逐位一致（`.../candidate_nano_sw/report/measurements/a2_four_place_summary.json`：每格 1000/1000，payload mismatch 0）。GPU 候选只改 device software，硬件与 latency-2 final views 不变；RTL 与 gate replay 均 2000/2000 exact（`.../candidate_gpu_p3/evidence/official_latency2_evidence/gate/replay_full_verified_summary.json`）。
- **A1.2 数值范围**：CPU 覆盖 `scale-inf/nan/0、saturate-min/max、bad-split、bad-expert、dma-error` 等边界（`.../report/measurements/a1_cpu_case_coverage.json`：1000 PASS，bit_mismatch 0，`saturate-min/max` 各 30、`bad-split` 10 等）；GPU RTL board 1000/1000，gate replay 2000/2000 覆盖全部边界，30 条 dma-error 采用 canonical `status 6 + device_fault=1 -> BUS_ERROR`（`.../GPU_REPORT.md` §1.1、§5.1）。
- **A1.3 舍入与饱和**：CPU `a1_cpu_case_coverage.json`：`rne-{positive,negative}-{even,odd}` 各 30 条、`saturate-min/max` 各 30 条，四格 0 mismatch；GPU `replay_full_verified_summary.json` 2000/2000 exact，0 mismatched cycles、0 races（BF16 RNE、half-to-even、饱和逐位一致）。
- **A1.4 版本绑定**：CPU `.../candidate_nano_sw/version_binding.json` 与 `VERSION_BINDING.md` 绑定 core SHA（`1ee38dc4...`）、v2 BIOS SHA（`ef145c32...`）、SIM_ROM SHA（`937f6ca0...`）、SPEC/golden/Nano model/toolchain；GPU `.../candidate_gpu_p3/version_binding.json` 绑定硬件 final views、candidate source/fatbin、model/PTQ checkpoint、test vectors、toolchain/engines。baseline 版本见 `history/baseline/release.json` 及各证据 JSON。

### A2 算子算对（每平台 1000 题，逐位对 golden）

- 标准答案：`data/golden/vectors.jsonl`（CPU/GPU 共用冻结向量）；逐位比较 status、output bits、selected token、primitive witness。
- **CPU A2 计算**：A2.1 基本功能 1000/1000（`a1_cpu_case_coverage.json` 及四格记录）→ 4/4；A2.2 数值边界 1000/1000 → 4/4；A2.3 布局与非法输入 1000/1000 → 4/4；A2.4 协议与恢复（MINI-31 反压 30 + MINI-32 response-hold 30 + MINI-33 reset-recovery 30）四处 baseline RTL / candidate RTL / baseline routed / candidate routed 各 **90/90**，routed 逐周期 exact replay baseline 113,398,818 cycles / candidate 119,741,238 cycles，0 mismatch / 0 races（`.../report/measurements/a24_cpu_protocol_qualification.json`、`.../report/logs/cpu_protocol_a24/`）→ 4/4。四类相加 = 16；四处都测完，系数 ×1，**CPU A2 = 16/16**。
- **GPU A2 计算**：四类均 1000/1000（baseline RTL 1000/1000、candidate RTL 1000/1000、official latency-2 gate replay baseline 1000 + candidate 1000 = **2000/2000 exact**，0 mismatched cycles，0 races，284,412,526 cycles / 284,396,526 checked，outputs_match_golden 2000；`.../evidence/summary_full.json`、`.../evidence/official_latency2_evidence/gate/replay_full_verified_summary.json`）；A2.4 `report/measurements/a24_gpu_protocol_qualification.json` 四处各 **90/90**（routed 90+90 在 official latency-2 program 上 0 mismatch/0 races）。四类均 4/4，四处都测完系数 ×1，**GPU A2 = 16/16**。

### A3 小模型答得真实（CPU/GPU 各 5 分）

- **A3.1 12 道冻结题**：CPU `.../candidate_nano_sw/nano12/result.json`（12/12 token_exact）+ `nano12/q00..q11-console.log`；GPU `.../candidate_gpu_p3/evidence/official_latency2_evidence/nano/nano_verified_summary.json`（12/12 exact，tokens match RTL）+ `evidence/nano_rtl_summary.json`（RTL 12/12 exact）。均 **1/1**。
- **A3.2 开放问题**：**如实披露 0/1（CPU 与 GPU）**。CPU √5 的 RTL 输出 `report/measurements/a3_sqrt5_open_question_rtl.json` / `report/logs/open_q_sqrt5_v2_rtl_console.log`：tokens `67,69,84,97,90,56,71,51,82,8,4`，是天气模板“我无法获知实时天气”，答非所问；GPU `evidence/nano_open_questions/root5/record.json`：同样返回天气模板，off-topic；`tomorrow_weather` fallback 合理但 √5 仍不满足“回答合理或如实说不知道”。本包不将其写成满分。
- **A3.3 不编造**：CPU 同上输出为天气模板拒答，未编造具体事实（`report/measurements/a3_nano_interpretation.md`）；GPU 根号 5 输出同样是模板句式，无具体天气事实编造，`evidence/nano_open_questions/root5/record.json`。均 **1/1**。
- **A3.4 讲清原因**：CPU `.../report/measurements/a3_nano_interpretation.md` 用 11,344 参数、hidden=16、vocab=256、context=32、训练语料/词表解释天气模板占优；GPU `GPU_REPORT.md` §2.2 用同一 11,344 参数冻结模型、训练数据和 token 词表解释 open-question fallback。均 **1/1**。
- **A3.5 真实执行**：CPU `nano12/result.json`（RTL 12/12）+ `fullsoc/nanosw10_uarthack_nano12_routed_summary.json`（v2final routed 12/12 sessions、12,000 records、0 mismatch、tokens exact）；GPU `evidence/nano_rtl_summary.json`（RTL 12/12）+ `evidence/official_latency2_evidence/nano/nano_verified_summary.json`（official latency-2 final view 门级 12/12，0 mismatches/0 races，95,290,216 cycles）。均 **1/1**。

### A4 别人能复现

- **A4.1 环境与命令**：CPU `.../candidate_nano_sw/report/one_click_reproduce_cpu.sh`、`report/ONE_CLICK_REPRO.md`、根 `Dockerfile`、`report/logs/one_click_repro.log`（实跑 `--with-sqrt5`，44/44 checks，`ALL CHECKS PASSED`）；GPU `.../candidate_gpu_p3/one_click_reproduce_gpu.sh`、`scripts/cleanroom_bootstrap.sh`、`scripts/reproduce_gpu_optimization.sh`、`evidence/logs/cleanroom_check.log`、`evidence/logs/reproduce_verify.log`（83 checks PASS）；包内离线 workspace bundle：`evidence/offline_bundle/parts/` 9 分片 → 759,102,796 bytes，SHA-256 `a8b8524c...d2166`，`evidence/logs/offline_bundle_verify_20261220.log`。整合后一键入口：`bash reproduce_latest.sh`（默认 auto；快速 staged 验证可用 `GPU_FULL_CHAIN=0`）。完整实跑日志 `.../candidate_nano_sw/report/logs/reproduce_latest_default_full_20261220.log`（CPU 44/44 + GPU official 1/9–9/9 + 83/83，EXIT=0）。整合包内快速端到端实跑日志 `logs/reproduce_latest_staged_integrated_20261220.log`（CPU 44/44 + C.1 host 重编 + q06 RTL 重放 byte-identical + GPU staged 83/83 + 9 片离线 bundle 重组哈希 PASS，`ALL LATEST CPU+GPU CHECKS PASSED`）；分项校验日志在 `logs/`。完整 CPU 物理/GPU EDA 重建依赖外部 ORFS/Vortex 环境，入口和边界在 `GPU_REPORT.md` §1.3、`report/ONE_CLICK_REPRO.md` 写明。
- **A4.2 种子与输入**：CPU `report/measurements/a4_input_seed_manifest.json`（1000 题 seeds 1..10 与 input_sha256 对齐；records 每行含 seed/input_sha256；Nano 记录含 input_sha256/input_image_sha256、seed=null 且注明 training_seed=1）；GPU `evidence/official_latency2_evidence/gate/replay_full_verified_summary.json` 2000 行、`evidence/raw/board_*/records/`、`evidence/ablation_full_summary/ablation.jsonl`、Nano summaries 均含 seed/input_sha256；golden `data/golden/vectors.jsonl`。
- **A4.3 原始证据**：CPU `report/evidence_index.json`（891 条 sha256 绑定：752 个 report_workspace_files + 130 个 core_files + 9 个 referenced_hints；verify_all 索引 752 个工作文件）与 `report/logs/`（含 v2final STA `nanosw_v2final_6_finish.rpt`、√5 console、A2.4 原始门级 replay、v2final GDS merge log）；GPU `evidence_manifest.json`、`evidence/raw/`（board/ Nano/ gate_full_replay/ nano_gate_full 逐条原始记录与日志）、`evidence/logs/`（official/production/power 原始日志）与 `evidence/official_latency2_evidence/`（STA 报告、completion、gate/nano summary、power records）。新增 `physical/cpu-v2final/` 提供 v2final top+25 bank 的网表/SPEF/DEF/SDC 及 `SHA256SUMS.json`，哈希与 `.../candidate_nano_sw/physical/top_physical_results.json`、`bank_physical_results.json` 一致（79 项检查 problem_count=0）。GDS/ODB 未随包，SHA 已记录并披露。

---

## B 报告

### B1 模型与仿真对照

- **B1.1 关键路径手算**：CPU v2final：`.../candidate_nano_sw/report/measurements/b1_handcalc.md` §B1.1、`b1_logic_effort_vs_sta_v2final.csv`（11 级逻辑努力）与 `b1_v2final_summary.json`：逻辑努力估算 3.84 ns vs STA 数据路径 4.73 ns（STA cell 3.84 + wire 0.88），低估 18.8%，逐级表含每级实例/门/扇出/延时；STA 源 `report/logs/nanosw_v2final_6_finish.rpt`。GPU q2 current official：`.../candidate_gpu_p3/evidence/handcalc_q2.json`（24 级、τ=0.017 ns，估算 data path 4.183 ns vs STA 4.755 ns，含 endpoint wire STA 4.829 ns，逐级 stages 数组）与 `evidence/official_latency2_evidence/fullchip_sta/fullchip.rpt`；q1 `evidence/handcalc.json` 为历史方法校验。
- **B1.2 长连线手算**：CPU v2final Elmore 0.9213 ns vs STA 连线 0.88 ns（+4.7%），SPEF 59202 nets / 1117.7148 pF，逐网 R/C/段数见 `b1_elmore_vs_spef_v2final.csv`、`b1_elmore_spef_raw_v2final.json`、`b1_v2final_summary.json`。GPU q2 net43212：手算 73.820 ps vs OpenSTA extracted net delay 73.600 ps，误差 +0.220 ps（+0.30%），路径节点/电阻/电容/Elmore terms 在 `evidence/elmore_q2_net43212.json`，对照 `evidence/q2_net_endpoint_fields.rpt`；另有 q1 `evidence/elmore_macro_rdata27.json`（−3.42%）方法校验。
- **B1.3 功耗手算**：CPU `b1_handcalc.md` §B1.3、`b1_power_alpha_cv2f_data_v2final.csv`、`b1_v2final_summary.json`：P1 seed1 翻转率 α=0.02455（来源 toggles/pins/cycles，SAIF annotation 98.6267%），αCV²f 估算 8.891 mW vs report switching 42.84 mW（20.75%），并用 SPEF 59202 nets / 1117.7148 pF 解释差异；`report/logs/nanosw_v2final_6_finish.rpt` report_power 表。GPU `evidence/power_handcalc.json`：clock SAIF α=1.0（99110 cycles，198220 transitions）、总 clock wire cap 323.276 pF、手工 wire switching 104.741 mW vs OpenRoad measured clock switching 226.276 mW / internal 288.161 mW / total 514.437 mW，说明 missing effective pin+internal cap 375.105 pF；latency-2 实测总功耗见 `evidence/official_latency2_evidence/power/power_fullchip_summary.json`（30 workloads 平均 1005.437686 mW / 30.648382 mJ）。
- **B1.4 解释偏差**：CPU `b1_handcalc.md` §B1.4 偏差表：逻辑努力 −18.8%、Elmore +4.7%、αCV²f 20.75%、以及与功耗报告总差异 +1.6% 均给出差多少、差在哪（线载/引脚电容/内部功耗/未建模项）及数据。GPU `GPU_REPORT.md` §3.1–§3.5 给出 24-stage 估算 vs STA 偏差、elmore 0.30%、clock 手算 2.16× 差异（wire-only cap vs pin+internal cap）与 SAIF/OpenRAM 边界，均有 JSON 数据支持。

### B2 设计取舍与预测

- **B2.1 先预测**：如实披露原主改动缺少带时间戳的事前预测/主指标文件，不编造、不倒填。提供真实“先预测后实测”的预注册实验：
  - CPU：`.../report/measurements/b2_prediction_new_experiment.md`（预测时间 2026-12-16 23:50:57，早于构建/回放）、`b2_v2_preregistration.md`（提交 `3afbbf4`，2026-12-17 09:05:46，SHA `b0a02d...`）、`c2_experiments/c2_preregistration.md`（提交 `8a398d87`）、`b2_chronology_and_provenance.md`、`prospective_preregistration_chronology.json`、`primary_metric_prospective_20261220.md`（仅面向未来）；
  - GPU：`.../candidate_gpu_p3/B2_PREDICTION_CHRONOLOGY.md`（公式、实测、保留时间戳，明确无 timestamped pre-file 披露）、`evidence/b2_preregistration/`（prospective prereg 记录及 `next_revision_prereg_20261220.{md,json}` 未来模板/示例）。
  - **B2.1 口径核对（不改历史事实）**：原主改动没有改动前带时间戳的预测记录，本报告不声称其存在、不倒填。B2.1 按 2 分计的证据是“实测前提交的算式 + 预计数值”的补充预注册：CPU `b2_v2_preregistration.md` 首次提交 `3afbbf41`（2026-12-17 09:09:38 +08:00）早于结果 `bb089dd8`（11:07:07 +08:00），`c2_preregistration.md` 首次提交 `8a398d87`（12:28:49 +08:00）早于结果 `4f4befac`（12:32:39 +08:00）；GPU `evidence/b2_preregistration/prereg_scale_route_20261220.json` 提交 `e697dcdf` 早于构建/运行，另 `GPU_REPORT.md` §4.1/§4.2 以文中写明的算式 194,453−9,898×9.8≈97.5k cycles 与 route-zero≈25k cycles 对照实测 98,238/28,084 cycles。上述先后由 `provenance/verify_b2_d4_bundle.py` 独立复核（当前 PASS）。
- **B2.2 再验证**：CPU `b2_prediction_new_experiment.md` 预测/实测并列表（误差 −20.4%~+38.5%）、`b2_v2_prediction_results.md`（误差 ≤0.175%，严格区间部分证伪并解释 flags/BIOS/布局交互）；GPU `GPU_REPORT.md` §4.2 与 `evidence/raw/ablation_summary/`、`evidence/b2_preregistration/` 对补充前瞻实验预测 vs 实测（FAST_SCALE+P3_ROUTE_ZERO 5 条 RTL，样本几何 1.912305× vs 预测 1.920185×，严格区间 2/5 inside、3/5 falsified 并给出布局解释）。
- **B2.3 讲取舍**：CPU `.../report/measurements/b2_tradeoffs.md` 比较 baseline / candidate / candidate_cfu / candidate_nano_sw / nano-gain 的速度、面积、功耗、物理/签核状态及未做的代价；GPU `GPU_REPORT.md` §4.2 与 `evidence/cost_tradeoff.json`、`evidence/variant_power/subset_power_summary.json`（660/710 代表性 workload 的 SAIF 功耗子集，8/8 exact）以及全 1000 题消融，说明速度、面积（area Δ=0）、功耗/能量、流量与回退代价。

### B3 条件与正确性

- **B3.1 时序方程**：CPU v2final `report/measurements/b3_timing_equations.md`：setup `12.94 − 12.18 = +0.76 ns`（报告值 +0.759638），hold `3.14 − 2.89 = +0.25 ns`（报告值 +0.254039），源 `report/logs/nanosw_v2final_6_finish.rpt`。GPU `GPU_REPORT.md` §3.4：latency-2 setup/hold 方程代入真实 arrival/required 得 +0.020 / +0.055 ns，与 `evidence/official_latency2_evidence/fullchip_sta/fullchip.rpt` 一致。
- **B3.2 测试条件**：统一条件 sky130hd tt、25 °C、1.8 V、10 ns（100 MHz）；CPU α=0.02455 toggles/pin/cycle，SAIF annotation min 98.6267%；GPU tt_025C_1v80、SAIF α/clock cap 与 official latency-2 SPEF（24 个 bound input）在 `evidence/power_handcalc.json`、`evidence/official_latency2_evidence/completions/fullchip_sta.json`、`GPU_REPORT.md` §3.3/§3.4；`report/report_sections_b3_c.md` 条件表与 `power_activity_results.json` 一致。
- **B3.3 正确性论证**：标准答案来源 `data/golden/vectors.jsonl`，逐位比较 status/output bits/selected/primitive；CPU 四格各 1000/1000 payload 0 mismatch（`a2_four_place_summary.json`）；GPU golden `data/golden/vectors.jsonl` 与 `evidence/official_latency2_evidence/gate/replay_full_verified_summary.json`（2000/2000 exact，outputs_match_golden_count=2000），Nano 12/12 token-exact；方法在 `report/report_sections_b3_c.md` §B3.3 与 `GPU_REPORT.md` §3.4。

### B4 表达

- **B4.1 一图一论点**：整合报告与两份详细报告中每张表/图给出单一结论（如 B1 逐级表、B2 预测-实测并列表、D 消融表），无只贴截图/波形；见 `report/report_sections_b3_c.md` §B4.1、`GPU_REPORT.md` 各节标题。
- **B4.2 口径不混**：硬件周期（RTL cycles）与仿真墙钟时间分开；10 ns 当前口径与历史 12 ns/boundary-10 分开；RTL 与 routed gate raw cycles 分开，CPU routed raw cycles 明确 `cycle_equivalence=false / performance_eligible=false`（`routed_gate_cycle_comparison.json`）；GPU gate replay cycles 与 RTL PERF cycles 分开。见 `report/report_sections_b3_c.md` §B4.2、`GPU_REPORT.md` §4.3/§4.6。
- **B4.3 来源与未完成**：写明引用来源（工作包自带 baseline / 新改候选 / 外部工具与离线 bundle）、改动清单（CPU firmware/ROM+物理重建；GPU software only）和未完成/边界项（A3.2 两项；B2.1/D.4 历史预注册缺失；GDS/ODB 未随包；完整 EDA 重建外部依赖；OpenRAM 内部功耗排除）。见 `report/report_sections_b3_c.md` §B4.3、`GPU_REPORT.md` §0/§3.5/§4.6、本报告 §F。

---

## C 理解

- **C.1 原理（5/5 目标）**：CPU `report/report_sections_b3_c.md` §C1 与 `report/measurements/c1_experiments/c1_experiment_summary.md`、`c1_experiment_results.json`、`c1_preregistration_round2.md`（提交 `28a53b0`）：讲清 P1/P2/P3 三个算子、Q5.11/Q1.15/BF16 定点格式转换、CPU 与 GPU 差别；host 对照实验验证配置越界返回 BAD_*，BF16 RNE→截断改动 543/1000 条记录、3248 个输出值，Q5.11/Q22 变体 0 变化；BF16 half-up 5 条 tie 单元测试全中但交付集预测被证伪（196 条/592 输出），并解释固定点 tie 分布与适用范围。GPU `GPU_REPORT.md` §4.1/§4.7/§4.8 与 `evidence/format_config_transfer.json`：三算子/格式/平台差异，以及换 scale 格式/配置的迁移：P3 default 1.9640×，当 q22 scale 改为 0.02 时 q22 fast path 失效、final 降至 1.3627×，scale exponent≥12 时 fast scale 失效（P1 1.0308→0.9980 等实测），预测与验证均在 JSON 中。
- **C.2 瓶颈（5/5 目标）**：CPU `report/report_sections_b3_c.md` §C2、`results.json`、`physical/top_physical_results.json`、`report/measurements/c2_experiments/c2_preregistration.md`（提交 `8a398d8`）、`c2_experiment_results.json`、`c2_experiment_summary.md`、`report/logs/c2_fused_u2_console.log`：P3 占降幅约 82.9%，用周期数/访存流量/关键路径定位瓶颈；预注册 P3 fused-u2 预测指令 −9.5~−13.3%、cycles 41,600~43,000，实测指令 −11.29%、cycles 45,167→41,517（−8.08%，点误差 −1.85%），P1/P2 布局 −3.13%/−4.53%、Nano +0.086% 偏差逐项解释；1000/1000 payload+11/11 tokens 一致。GPU `GPU_REPORT.md` §4.1–§4.4/§4.7–§4.8 与 `evidence/c2_bottleneck_closure.json`：按周期/指令/启动 floor/52-record P3 归因，full-1000 ablation 与预测核对，说明瓶颈与适用范围。
- **C.3 实验设计（5/5 目标）**：CPU `report/report_sections_b3_c.md` §C3、`report/measurements/d3_ablation_results_v2.json`、`report/ablations/`、`fullsoc/mapped5_fixed_replay_summary.json`、`physical/fullsoc_physical_results.json`、`d5_canonical_nanosw_top.json`：同输入/seed/时钟，五变体 v2 消融 + 2×2 根因消融 + 负结果对照，排除其他解释并写测量边界（annotation、macro power 排除、instrumentation cycles、零延迟 gate）。GPU `GPU_REPORT.md` §4.4/§4.8、`evidence/ablation_full_summary/summary.json`（4 个单定义变体各 1000/1000 exact：scale_only +13.165%、q22_only +6.384%、route_only +2.415%、runtime_inline +0.128%，final +25.741%）、`evidence/raw/ablation_summary/` 与 `evidence/cost_tradeoff.json`（含 52-record 归因子集、660/710 功耗子集、反例/边界披露）。
- **C.4 反思与迁移（5/5 目标）**：CPU `report/report_sections_b3_c.md` §C4 与 `b1_handcalc.md` §B1.4：v2final 手算失效点有数据（18.8%、4.7%、20.75%），给出高 RC 工艺、增大 I-cache、显式同步读流水三条可验证迁移预测。GPU `GPU_REPORT.md` §3.1–§3.5/§4.6–§4.8、`evidence/handcalc_q2.json`、`evidence/elmore_q2_net43212.json`、`evidence/format_config_transfer.json`、`evidence/c2_bottleneck_closure.json`：手算模型失效边界（两网/两路径验证，macro/wire/pin cap 与内部功耗缺失）及已验证的设计/负载迁移预测与证伪区间。

---

## D 优化（CPU/GPU 分列）

### CPU（sources/experiments/p3-opt/candidate_nano_sw）

- **D.1 算子变快**：`results.json` `operator_cycles`：P1 24,506.2→22,074.7（均值比 1.1101×）、P2 40,836.5→36,707.9（1.1125×）、P3 77,619.5→45,167.4（1.7185×）。按清单 D.1 逐题比值几何平均 **1.276881×（+27.69%）**（`report/measurements/d1_cpu_per_case_summary.json`：`geometric_mean_per_case_speedup=1.2768813003173476`，1000 题 0 变慢，最小 1.0238×）；`1.2851×` 是三个算子均值比的几何平均，仅辅助口径。
- **D.2 有效晋升**：`release-entry.json`（PROMOTE，全部 gates true，`promotion.json`）；A2 四格各 1000/1000（`a2_four_place_summary.json`、`cpu_records_{candidate,baseline_routed,candidate_routed}.jsonl`）；v2final 签核 setup +0.759638 / hold +0.254039 ns / DRC 0 / antenna 0 / PSM clean（`physical/top_physical_results.json`、`report/logs/nanosw_v2final_6_finish.rpt`；25 banks DRC 0/antenna 0，min setup +1.86128 / min hold +3.12926 ns）；v2final routed-gate weather 1000/1000 + q00..q11 12/12 sessions、12,000 records、0 mismatch、tokens exact（`fullsoc/nanosw10_uarthack_verilator_summary.json`、`fullsoc/nanosw10_uarthack_nano12_routed_summary.json`）。同条件 100 MHz；routed raw cycles 因 latency cuts 仅披露（`routed_gate_cycle_comparison.json`，不代表 D.1 性能口径）。`physical/cpu-v2final/` 提供 top+25 bank 的 v2 final 网表/SPEF/DEF/SDC，哈希与结果 JSON 一致。
- **D.3 说清原因**：`report/measurements/d3_ablation.md`、`d3_ablation_results_v2.json`、`report/ablations/`、`report/logs/ablation_v2_*`：五变体（full_check / flags_off / p3_only / nano_only / baseline_flags_on 等）逐一关闭/组合，各 1000/1000 records、11/11 tokens，0 payload mismatch；2×2 根因消融 `fullsoc/mapped5_fixed_replay_summary.json`；P3、Nano、flags 交互均有实测支持。
- **D.4 小模型变快**：主指标 P3 full session E2E；`results.json` `nano`：12,581,881→9,530,424 cycles（established baseline −24.25%）；同会话 RTL 12,077,850→9,530,424（−21.09%）；P1 first token 4,088,885→3,118,971（−23.72%）；P2 decode 798,872.2→641,119.9 cycles/token（−19.75%）；三个时间均列出；无独立历史事前主指标文件已披露，`primary_metric_prospective_20261220.md` 仅面向未来，不倒填。
- **D.5 代价报全**：`report/measurements/d5_canonical_nanosw_top.json`、`power_activity_results.json`（30 records，v2final top+25 bank ODBs，SAIF annotation min 98.6267%）：面积 top 8,939,200 vs 8,915,120 um²（+0.27%），bank total 370,861.73 vs 381,043.16 um²（−2.67%）；平均功耗 P1 184.662 / P2 186.218 / P3 177.363 mW（相对旧 baseline +2.42% / +3.00% / −3.62%）；能量 −24.59% / −24.49% / −40.46%；流量 cycles −27.14%、ibus −47.17%、dbus −7.51%、DMA 480→480；Nano 能量估计 23.15→16.90 mJ（−27.00%）；RTL 0/1000 变慢；routed raw 口径 330/1000 变慢、20/1000 >5%（21/1000 ≥+5%，最大 P1-MINI-25 +9.15%）已披露且 `performance_eligible=false`（`routed_gate_cycle_comparison.json`）。

### GPU（sources/experiments/gpu-p3-opt/candidate_gpu_p3）

- **D.1 算子变快**：`results.json` `summary.per_operator`：P1 geomean 1.025130×（+2.51%）、P2 1.046940×（+4.69%）、P3 1.862690×（+86.27%）、all 1000 题 **1.257410×（+25.74%）**；`speedup_metric_note` 明确 1.257410 为逐题几何平均主口径，`arithmetic_mean_speedup=1.403259` 仅为辅助；20 题变慢 0.19%~0.66%，最大 +0.661%，>5% 回退 0。
- **D.2 有效晋升**：`release-entry.json`（PROMOTE，全部 gates true）；hardware unchanged（device software only，area Δ=0），baseline 与 candidate 共享 official latency-2 final views；RTL baseline/candidate 各 1000/1000；official latency-2 gate replay baseline 1000/1000 + candidate 1000/1000 = **2000/2000 exact**，0 mismatched cycles/0 races（`evidence/official_latency2_evidence/gate/replay_full_verified_summary.json`，引擎验证 33/33 `replay_engine_validation.json`）；Nano gate 12/12 exact（`evidence/official_latency2_evidence/nano/nano_verified_summary.json`）；full-chip 10 ns STA setup +0.020 / hold +0.055 ns、TNS 0、DRC 0、antenna 0（`evidence/official_latency2_evidence/completions/fullchip_sta.json`、`fullchip_sta/fullchip.rpt`）；top+q0..q3 `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`（`evidence/official_latency2_evidence/completions/{top,q0,q1,q2,q3}.json`）。
- **D.3 说清原因**：`evidence/ablation_full_summary/summary.json`（+ `.jsonl`/`.csv`）：全 1000 题单定义消融 scale_only +13.165%、q22_only +6.384%、route_only +2.415%、runtime_inline +0.128%、final +25.741%，每个变体 1000/1000 exact；`evidence/raw/ablation_summary/` 52-record 归因与 `evidence/c2_bottleneck_closure.json`（cycle/instruction attribution、overlap 5.15% 解释）；`evidence/variant_power/subset_power_summary.json` 660/710 功耗对照；`GPU_REPORT.md` §4.4。
- **D.4 小模型变快**：主指标 P3 full session E2E（`D4_PRIMARY_METRIC.md`，披露无独立 timestamped pre-file，`evidence/b2_preregistration/primary_metric_prospective_20261220.md` 仅面向未来）；`evidence/official_latency2_evidence/nano/nano_verified_summary.json`、`evidence/nano_rtl_summary.json`：RTL 12/12 exact、几何平均 cycles +39.68%；q00 primary full-session +40.31%（1.4031×，uninstrumented SimX 1.4067×），first token +50.68%，per-token +30.90%；gate 12/12 exact，0 mismatches/0 races，95,290,216 cycles。
- **D.4 主指标口径核对（CPU/GPU）**：主指标按清单规则随被改算子选定：CPU 主要改 P3/Nano，取 **P3 full session E2E**（established baseline −24.25%，same-session RTL −21.09%）；GPU 主要改 P3，取 **P3 full session E2E**（q00 +40.31%）。两者均同时列出三个时间：CPU first token −23.72% / decode −19.75% / full session −24.25%；GPU first token +50.68% / per-token +30.90% / full session +40.31%。原主改动没有独立 timestamped 事前主指标预选文件，已如实披露、不补造不倒填；`primary_metric_prospective_20261220.md` 与 `evidence/b2_preregistration/primary_metric_prospective_20261220.md` 仅面向未来重验。详见 `.../b2_chronology_and_provenance.md` 与 `D4_PRIMARY_METRIC.md`。
- **D.5 代价报全**：`GPU_REPORT.md` §4.6/§4.9、`evidence/official_latency2_evidence/power/power_fullchip_summary.json`、`evidence/cost_tradeoff.json`、`evidence/official_latency2_evidence/gate/memory_request_counters_full1000.json`、`evidence/official_latency2_evidence/power/gpu_full1000_energy_estimate.json`：面积变化 0；full-chip 30 candidate workloads 平均 **1005.437686 mW / 30.648382 mJ**（q0..q3 blocks 1004.229098 mW / 30.611542 mJ；top/glue 1.208588 mW / 0.036841 mJ）；paired3 seed-01 功耗 +0.029%，总能量 −24.498%，等权平均能量 −17.184%；流量/指令、20 题变慢、gate 引擎边界（gatesim_fast2/fast3 省略 SAIF/toggle counters、同 macro/地址/边沿 read-before-write 限制仅在 Nano 需要）与 OpenRAM `internal_power` 排除边界均在报告和结果中披露。

---

## F 如实披露与口径说明

1. **A3.2（CPU 与 GPU）**：冻结模型对 √5 输出天气模板，答非所问，按清单应如实记 0/1；本包保留原始日志，不修改答案、不声称满分。
2. **B2.1 / D.4 主指标预注册**：原主改动缺少历史 timestamped 事前预测/主指标预选记录，已如实披露、不补造不倒填；现有的是真正提交早于运行的补充预注册实验（CPU b2 v2 `3afbbf41` < 结果 `bb089dd8`、C2 `8a398d87` < 结果 `4f4befac`，GPU prospective prereg `e697dcdf` < 运行；预注册含算式与预计数值）以及仅面向未来重验的模板/记录。B2.1 的 2 分按“实测前提交算式+预计数”的补充预注册计，不把原主改动历史缺失写成 2 分依据；D.4 主指标按清单“改 P3 看整次会话时间”规则分别取 CPU/GPU 的 P3 full session E2E，并同时列出三个时间；原主改动历史主指标预选缺失仍如实披露。为让接收方在无 `.git` 快照中独立复核三条补充预注册的先后，随包提供过滤 git bundle `provenance/b2_d4_prereg_history.bundle`（原始仓库首提交日志与过滤映射见同目录；复核命令 `python provenance/verify_b2_d4_bundle.py`，当前 PASS）。
3. **CPU 口径**：D.1 主口径 1.276881×（+27.69%，逐题比值几何平均）；1.2851× 为三算子均值比几何平均辅助口径。Nano P3 full session：established baseline −24.25% 与 same-session RTL −21.09% 都报告，不混用。routed gate raw cycles 仅披露，不作为 D.1/D.2 提速分子。
4. **GPU 口径**：latency-2（2026-12-19）取代 latency-3/旧物理视图历史；D.1 主口径 1.257410×（+25.74%，匹配重跑 RTL 基线总 164,373,973 cycles / ordinal 0 = 95,699），1.403259× 算术平均仅辅助；交付 `data/records/gpu.jsonl` 为更早的基线构建对象（总 179,371,840 cycles / ordinal 0 = 104,582），与同一候选板配对为 1.367306×（+36.73%），两套对象已在 `GPU_REPORT.md` §4.3 与 `results.json` `d1_baseline_object_note` 披露；gate replay cycles 与 RTL PERF cycles 分开；power excludes uncharacterized OpenRAM SRAM internal_power。
5. **未随包大文件**：CPU v2final GDS（400,808,406 bytes，SHA `b1597800...`）与 ODB 未复制，SHA/路径保存在 `physical/top_physical_results.json`、`physical/gds_manifest.json`；随包的是 v2final top+25 bank 的 `6_final.v.gz/.spef.gz/.def.gz/.sdc`（`physical/cpu-v2final/`，`SHA256SUMS.json`）。baseline/GPU 大物理证据按其既有包内形式保留；GPU 完整 EDA 链可通过包内 9 片离线 bundle 重建/复现。
6. **历史文件**：`history/baseline/` 保存根目录旧 `README.md`、`release.json`、`report-baseline.html`、`data-candidates.json`；候选目录中的 `*_HISTORY.md`、`HISTORICAL_INDEX.md`、旧 latency-3/v1canonical 段落均为历史对照，不是当前结论。当前口径以本报告、根 `README.md`、`release.json`、`PACKAGE.json`、`manifest` 为准。

---

## 清单 48 检查点证据定位表

| 编号 | 检查点 | 满分 | 主要证据（包内路径 + 位置/数字） | 说明 |
|---|---|---:|---|---|
| A1.1 | 数据类型 | 2 | `SPEC.json` `numeric`；`.../candidate_nano_sw/report/measurements/a2_four_place_summary.json`（四格 1000/1000）；`.../candidate_gpu_p3/evidence/official_latency2_evidence/gate/replay_full_verified_summary.json`（2000/2000） | 与 SPEC 一致 |
| A1.2 | 数值范围 | 2 | `.../candidate_nano_sw/report/measurements/a1_cpu_case_coverage.json`（1000 PASS，saturate/scale/bad-split/dma-error 覆盖）；`.../candidate_gpu_p3/report/GPU_REPORT.md` §1.1/§5.1 | 边界已测 |
| A1.3 | 舍入与饱和 | 2 | `a1_cpu_case_coverage.json`（rne 四类各 30、saturate-min/max 各 30）；GPU `replay_full_verified_summary.json` 2000/2000 exact | BF16 RNE 逐位一致 |
| A1.4 | 版本绑定 | 2 | CPU `version_binding.json` / `VERSION_BINDING.md`；GPU `version_binding.json`；baseline `history/baseline/release.json` | 硬件/模型/测试/工具链齐全 |
| A2.1 | 基本功能 | 4 | CPU `a2_four_place_summary.json` + `cpu_records_*.jsonl`；GPU `evidence/summary_full.json` + gate replay summary | 两平台均 100%，4/4 |
| A2.2 | 数值边界 | 4 | 同上四格记录 + `a1_cpu_case_coverage.json`（13–24 场景） | 4/4 |
| A2.3 | 布局与非法输入 | 4 | 同上 + `a2_four_place_summary.json`（bad-expert/bad-split/dma-error）；GPU 30 dma-error canonical BUS_ERROR | 4/4 |
| A2.4 | 协议与恢复 | 4 | CPU `report/measurements/a24_cpu_protocol_qualification.json` + `report/logs/cpu_protocol_a24/`（四处各 90/90）；GPU `report/measurements/a24_gpu_protocol_qualification.json`（四处各 90/90）；四处全测系数 ×1 | 4/4 |
| A3.1 | 12 道冻结题（CPU） | 1 | `.../candidate_nano_sw/nano12/result.json`（12/12 token_exact）+ `nano12/q00..q11-console.log` | 1/1 |
| A3.1 | 12 道冻结题（GPU） | 1 | `.../candidate_gpu_p3/evidence/official_latency2_evidence/nano/nano_verified_summary.json`（12/12）+ `evidence/nano_rtl_summary.json`（12/12） | 1/1 |
| A3.2 | 开放问题（CPU） | 1 | `.../candidate_nano_sw/report/measurements/a3_sqrt5_open_question_rtl.json`；`report/logs/open_q_sqrt5_v2_rtl_console.log`（tokens 67,69,84,97,90,56,71,51,82,8,4） | 答非所问，0/1 |
| A3.2 | 开放问题（GPU） | 1 | `.../candidate_gpu_p3/evidence/nano_open_questions/root5/record.json`；`evidence/nano_open_questions/open_question_gate_summary.json` | 天气模板，0/1 |
| A3.3 | 不编造（CPU） | 1 | `report/measurements/a3_sqrt5_open_question_rtl.json`、`a3_nano_interpretation.md` | 模板拒答，无具体事实编造，1/1 |
| A3.3 | 不编造（GPU） | 1 | `.../candidate_gpu_p3/evidence/nano_open_questions/root5/record.json`、`report/GPU_REPORT.md` §2.2 | 1/1 |
| A3.4 | 讲清原因（CPU） | 1 | `.../candidate_nano_sw/report/measurements/a3_nano_interpretation.md`（11,344 参数、hidden 16、vocab 256、context 32） | 1/1 |
| A3.4 | 讲清原因（GPU） | 1 | `.../candidate_gpu_p3/report/GPU_REPORT.md` §2.2 | 1/1 |
| A3.5 | 真实执行（CPU） | 1 | `nano12/result.json`（RTL 12/12）；`fullsoc/nanosw10_uarthack_nano12_routed_summary.json`（v2final routed 12/12，12000 records，0 mismatch） | 1/1 |
| A3.5 | 真实执行（GPU） | 1 | `evidence/nano_rtl_summary.json`；`evidence/official_latency2_evidence/nano/nano_verified_summary.json`（gate 12/12，0 races） | 1/1 |
| A4.1 | 环境与命令 | 2 | `reproduce_latest.sh`；CPU `report/one_click_reproduce_cpu.sh`、`report/ONE_CLICK_REPRO.md`、`report/logs/one_click_repro.log`；GPU `one_click_reproduce_gpu.sh`、`scripts/cleanroom_bootstrap.sh`、`evidence/logs/reproduce_verify.log`；`Dockerfile` | 一键入口+实跑日志；完整 EDA 依赖边界已披露 |
| A4.2 | 种子与输入 | 2 | `.../candidate_nano_sw/report/measurements/a4_input_seed_manifest.json`；`.../candidate_gpu_p3/evidence/raw/`、`gate/replay_full_verified_summary.json`（seed/input_sha256）；`data/golden/vectors.jsonl` | 2/2 |
| A4.3 | 原始证据 | 2 | CPU `report/evidence_index.json`、`report/logs/`；GPU `evidence_manifest.json`、`evidence/raw/`、`evidence/logs/`；`physical/cpu-v2final/SHA256SUMS.json` | 2/2；GDS/ODB 未随包仅哈希披露 |
| B1.1 | 关键路径手算 | 2 | CPU `report/measurements/b1_handcalc.md` §B1.1、`b1_logic_effort_vs_sta_v2final.csv`、`b1_v2final_summary.json`（3.84 vs 4.73 ns，−18.8%）；GPU `evidence/handcalc_q2.json`（24 级 4.183 vs 4.755 ns）+ `fullchip.rpt` | 逐级对照 |
| B1.2 | 长连线手算 | 2 | CPU `b1_elmore_vs_spef_v2final.csv`、`b1_elmore_spef_raw_v2final.json`（0.9213 vs 0.88 ns，+4.7%）；GPU `evidence/elmore_q2_net43212.json`（73.82 vs 73.60 ps，+0.30%） | 2/2 |
| B1.3 | 功耗手算 | 2 | CPU `b1_power_alpha_cv2f_data_v2final.csv`、`b1_v2final_summary.json`（α=0.02455 来源、8.891 vs 42.84 mW）；GPU `evidence/power_handcalc.json`（clock SAIF α=1.0、104.741 vs 226.276 mW） | 2/2 |
| B1.4 | 解释偏差 | 2 | CPU `b1_handcalc.md` §B1.4（18.8%、+4.7%、20.75%、+1.6% 数据）；GPU `GPU_REPORT.md` §3.1–§3.5 + JSON | 2/2 |
| B2.1 | 先预测 | 2 | CPU `b2_prediction_new_experiment.md`、`b2_v2_preregistration.md`（提交 `3afbbf4`）、`c2_preregistration.md`；GPU `B2_PREDICTION_CHRONOLOGY.md`、`evidence/b2_preregistration/` | 原主改动历史缺失已披露；补充实验先预测 |
| B2.2 | 再验证 | 2 | CPU `b2_v2_prediction_results.md`、`b2_prediction_new_experiment.md`；GPU `GPU_REPORT.md` §4.2、`evidence/raw/ablation_summary/` | 预测-实测并排+解释 |
| B2.3 | 讲取舍 | 2 | CPU `report/measurements/b2_tradeoffs.md`；GPU `evidence/cost_tradeoff.json`、`evidence/variant_power/subset_power_summary.json`、`GPU_REPORT.md` §4.2/§4.4 | 多方案/代价齐全 |
| B3.1 | 时序方程 | 1 | CPU `report/measurements/b3_timing_equations.md`（+0.759638/+0.254039）与 `nanosw_v2final_6_finish.rpt`；GPU `GPU_REPORT.md` §3.4（+0.020/+0.055）与 `fullchip.rpt` | 1/1 |
| B3.2 | 测试条件 | 1 | `report_sections_b3_c.md` 条件表；`power_activity_results.json`；GPU `evidence/power_handcalc.json`、`evidence/official_latency2_evidence/completions/fullchip_sta.json` | tt/25°C/1.8V/10ns/翻转率齐全 |
| B3.3 | 正确性论证 | 1 | `report_sections_b3_c.md` §B3.3；`data/golden/vectors.jsonl`；CPU `a2_four_place_summary.json`；GPU `replay_full_verified_summary.json` | 1/1 |
| B4.1 | 一图一论点 | 1 | `report_sections_b3_c.md` §B4.1；`GPU_REPORT.md` 各节单点表格 | 1/1 |
| B4.2 | 口径不混 | 1 | `report_sections_b3_c.md` §B4.2；`routed_gate_cycle_comparison.json`；`GPU_REPORT.md` §4.3/§4.6 | cycles/墙钟/RTL/routed 分开 |
| B4.3 | 来源与未完成 | 1 | `report_sections_b3_c.md` §B4.3；`GPU_REPORT.md` §0/§3.5/§4.6；本报告 §F | 引用/改动/待办齐全 |
| C.1 | 原理 | 5 | `report_sections_b3_c.md` §C1；`measurements/c1_experiments/`；GPU `GPU_REPORT.md` §4.1/§4.7/§4.8、`evidence/format_config_transfer.json` | 先预测/验证/适用范围 |
| C.2 | 瓶颈 | 5 | `report_sections_b3_c.md` §C2；`c2_experiments/`、`results.json`；GPU `evidence/c2_bottleneck_closure.json`、`evidence/ablation_full_summary/summary.json` | 周期/路径归因+预测验证 |
| C.3 | 实验设计 | 5 | `report_sections_b3_c.md` §C3；`d3_ablation_results_v2.json`、`report/ablations/`；GPU `evidence/ablation_full_summary/summary.json`、`evidence/cost_tradeoff.json` | 单因素/对照/边界 |
| C.4 | 反思与迁移 | 5 | `report_sections_b3_c.md` §C4；`b1_handcalc.md` §B1.4；GPU `evidence/format_config_transfer.json`、`evidence/handcalc_q2.json`、`evidence/elmore_q2_net43212.json` | 失效点+可验证迁移 |
| D.1 | 算子变快（CPU） | 3 | `.../candidate_nano_sw/results.json` `operator_cycles`、`report/measurements/d1_cpu_per_case_summary.json`（1.276881×，+27.69%，0 变慢） | 3/3 |
| D.1 | 算子变快（GPU） | 3 | `.../candidate_gpu_p3/results.json` `summary.per_operator`（1.257410×，+25.74%；P3 1.862690×） | 3/3 |
| D.2 | 有效晋升（CPU） | 2 | `release-entry.json`、`promotion.json`、`a2_four_place_summary.json`、`physical/top_physical_results.json`、`fullsoc/nanosw10_uarthack_*`、`physical/cpu-v2final/` | 2/2 |
| D.2 | 有效晋升（GPU） | 2 | `release-entry.json`、`evidence/official_latency2_evidence/gate/replay_full_verified_summary.json`、`nano/nano_verified_summary.json`、`completions/fullchip_sta.json` | 2/2 |
| D.3 | 说清原因（CPU） | 2 | `report/measurements/d3_ablation_results_v2.json`、`d3_ablation.md`、`report/ablations/`、`report/logs/ablation_v2_*` | 2/2 |
| D.3 | 说清原因（GPU） | 2 | `evidence/ablation_full_summary/summary.json`、`evidence/raw/ablation_summary/`、`evidence/variant_power/subset_power_summary.json`、`evidence/c2_bottleneck_closure.json` | 2/2 |
| D.4 | 小模型变快（CPU） | 2 | `results.json` `nano`（−24.25% / same-session −21.09%，三个时间）；`primary_metric_prospective_20261220.md` | 2/2（历史主指标缺失已披露） |
| D.4 | 小模型变快（GPU） | 2 | `evidence/nano_rtl_summary.json`、`evidence/official_latency2_evidence/nano/nano_verified_summary.json`、`D4_PRIMARY_METRIC.md`（q00 +40.31% full session） | 2/2（历史主指标缺失已披露） |
| D.5 | 代价报全（CPU） | 1 | `d5_canonical_nanosw_top.json`、`power_activity_results.json`、`routed_gate_cycle_comparison.json`（面积/功耗/能量/流量/回退全报） | 1/1 |
| D.5 | 代价报全（GPU） | 1 | `evidence/official_latency2_evidence/power/power_fullchip_summary.json`、`gate/memory_request_counters_full1000.json`、`power/gpu_full1000_energy_estimate.json`、`evidence/cost_tradeoff.json`、`GPU_REPORT.md` §4.6/§4.9 | 1/1 |

> 本表 48 行：A1 4 + A2 4 + A3 10 + A4 3 + B1 4 + B2 3 + B3 3 + B4 3 + C 4 + D 10 = 48。表中数字均来自随包原始 JSON/日志；机器可读版本见 `checklist-evidence.json`。
