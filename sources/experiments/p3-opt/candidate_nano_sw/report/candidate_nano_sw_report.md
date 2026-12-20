# CPU P3 + Nano 软件候选最终报告（candidate_nano_sw，v2final 完整物理闭环）

> 状态：**PROMOTE**。v2 UART-IRQ workaround BIOS（`ef145c32...`，12,428 words）下 RTL/Nano12、D.3 五消融、v2final 25 bank + top 物理签核、GDS、D.5 30-window power、routed-gate weather 1000 records 与 q00..q11 12/12 sessions 全部 PASS。
> 数据基线：`sources/experiments/p3-opt/candidate_nano_sw`（release id `cpu-p3-nano-sw`）。本报告不使用 Desktop `report.html` 的 C1 数据。

## 1. 版本与改动

- 基线：冻结 `VexRiscv_Full_4k`，core/ISA/cache 未改。
- 候选：P3 scalar（fused GEMV、16×16 特化、Q5.11/Q22 requant）+ Nano expert（full 16×16 fused/4× unroll、-O2）+ BIOS `-ffunction-sections -fdata-sections -Wl,--gc-sections`。
- firmware/ROM：baseline 12,558 -> candidate **12,428 words**；v2 BIOS 在 canonical top 的 UART TX-pending 电平 IRQ 上采用与 baseline-official 相同的 TX-enable gating workaround；`firmware_workaround/object_diff.json` 证明仅 `libbase/uart.o` + relinked BIOS 改变。
- 物理：v2final 25 个 registered ROM bank 用 v2 BIOS 行为源重做（300×300 um、met4、density 0.25），top 用新 bank abstracts 重新布局布线、8 轮 antenna repair、finish、GDS merge。旧 v1canonical top/bank ODB 覆盖事件已成为历史；当前交付对象完全绑定 v2final。

## 2. 关键结果

### 2.1 正确性与版本

- 1000/1000 delivered records；12 Nano sessions 各 1000 records（12,000 checks，0 mismatch）；12/12 tokens exact。
- A2 四格：baseline RTL / candidate RTL / baseline routed / candidate routed 各 1000/1000、payload mismatch 0（`measurements/a2_four_place_summary.json` PASS）。
- **A2.4 协议四处 90 条实测**（MINI-31 UART 反压 30 + MINI-32 逐字节 hold 30 + MINI-33 2000-cycle 额外复位恢复 30，ordinals 300–329/630–659/960–989，目标记录放 slot 0）：baseline RTL（交付 `data/records/cpu.jsonl` 的 90 条真实 `protocol_events`）、candidate RTL（新跑 90/90）、baseline routed、candidate routed 全部 **90/90 PASS**；每处 `completions=1`、`completions_before_reset=0`、`stability_violations=0`，backpressure/hold 30/30 有 `stalled_cycles>0`，reset-recovery 30/30 满足 `reset_cycle>armed_cycle` 且 payload 逐位一致。routed 两处使用与 routed top 同构的边界 RTL（DFI output register + read-valid alignment + ROM request boundary）执行原始协议脚本，并对全部 90 条 trace 在 routed 门级 program 上逐周期精确重放：baseline **90/90 exact**（113,398,818 cycles，checked 113,398,728，0 mismatch、0 races），candidate **90/90 exact**（119,741,238 cycles，checked 119,741,148，0 mismatch、0 races）。汇总与原始记录：`measurements/a24_cpu_protocol_qualification.json`、`logs/cpu_protocol_a24/`。
- A3.5 routed gate：v2final weather 1000/1000 records、0 mismatch、11/11 tokens；q00..q11 12/12 sessions、12,000 records、0 payload mismatch、题目 tokens 全一致（`fullsoc/nanosw10_uarthack_verilator_summary.json`、`fullsoc/nanosw10_uarthack_nano12_routed_summary.json`）。
- 数值契约遵循 `SPEC.json`；版本绑定见 `version_binding.json` / `VERSION_BINDING.md`。

### 2.2 算子周期（v2 RTL，1000 题均值）

| Operator | Baseline | Candidate | Speedup |
|---|---:|---:|---:|
| P1 | 24,506.2 | 22,074.7 | 1.1101× |
| P2 | 40,836.5 | 36,707.9 | 1.1125× |
| P3 | 77,619.5 | 45,167.4 | 1.7185× |
| 三算子均值比几何平均（辅助口径） | | | 1.2851× (+28.51%) |
| 逐题比值几何平均（清单 D.1 口径） | | | **1.2769× (+27.69%)** |

清单 D.1 采用逐题比值几何平均 **1.2769× (+27.69%)**（1000 题逐题 `baseline_cycles/candidate_cycles` 的几何平均）；1.2851× 是三算子均值比的几何平均，仅作辅助口径。证据 `results.json`、`cpu_records_candidate.jsonl`、`d3_ablation_results_v2.json`。

**D.2 路由网表口径补充（保护性披露）**：baseline routed 与 candidate routed 均为 100 MHz / sky130hd tt 25 °C 1.8 V、同一 independent-SDRAM harness；按 routed raw cycles 计算，1000 题整体几何 **1.1858×**（P1 1.0386×、P2 1.0268×、P3 1.5703×），整体仍 >0.1%。但 routed raw counters 属 latency-changed（`cycle_equivalence=false`、`performance_eligible=false`），正式性能收益仍只用 RTL 周期；该口径只用于说明“即使按 routed raw counter，整体也非变慢”。逐题 330/1000 条 raw cycles 更高（20 条 >5%，另有 1 条恰好 +5.0%，≥5% 共 21 条；最大 P1-MINI-25 +9.15%），已按 D.5 要求披露在 `measurements/routed_gate_cycle_comparison.json`。

### 2.3 NanoChat（P3 主指标：完整会话 E2E）

- baseline 12,581,881 cycles -> candidate **9,530,424 cycles（−24.25%）**；125.819 -> 95.304 ms @100 MHz
- 同会话 RTL baseline 12,077,850 -> 9,530,424（−21.09%）
- P1 first token 4,088,885 -> 3,118,971（−23.72%）；P2 decode 798,872.2 -> 641,119.9（−19.75%）
- tokens：`67,69,84,97,90,56,71,51,82,8,4`

### 2.4 物理与功耗（v2final）

- **top**：setup **+0.759638 ns**，hold **+0.254039 ns**，Fmax **108.22 MHz**（保守口径：由 10 ns 签核最差 setup slack +0.759638 ns 推得最小周期 9.240362 ns；原始 `report/logs/nanosw_v2final_6_finish.rpt` 的 `report_clock_min_period` 行打印 9.06 ns/110.37 MHz，该行较乐观，签核与报告采用保守的 108.22 MHz），DRC **0**，antenna **0**，PSM `All shapes on net VDD/VSS are connected`；stdcells 270,258，area 8,939,200 µm²，GDS 400,808,406 bytes SHA `b1597800ffb1f673c32d2a146df4e53326165c07b7bc1fab73fc3a38f333e63e`，netlist SHA `bf20c2f478c4d75166674f5c43c8462cb06cd4bc954da990552443adeed1ac15`。
- **25 banks**：DRC 0 / antenna 0，min setup **+1.861 ns**，min hold **+3.129 ns**；全 12,800 words 功能 sweep 0 mismatch。
- **D.5 30-seed activity power**（v2final top+bank ODB，无 legacy bank 复用）：
  - P1 184.662 mW（baseline 180.297，2.42%）
  - P2 186.218 mW（3.00%）
  - P3 177.363 mW（-3.62%）
  - annotation min 98.6267%；OpenRAM analytical internal power 排除；能量 delta P1/P2/P3 -24.59/-24.49/-40.46%。
- **D.5 功耗披露**：v2final 重建后的瞬时平均功耗 P1/P2 比旧 baseline 高 +2.42%/+3.00%（均 <5% 晋升上限），P3 为 −3.62%；能量仍全部下降（−24.59%/−24.49%/−40.46%）；原因是新物理重建与实际 v2 workload 活动，旧 v1canonical 数据仅作历史对照。
- 流量（v2 RTL 1000 records）：cycles 47,585,882 -> 34,670,586（-27.14%），ibus -47.17%，dbus -7.51%，DMA 480 -> 480；面积 +0.27%（top），bank 面积 -2.67%；无约束回退（RTL 1000 题无变慢，最小 1.0238×）。
- **D.5 routed raw-cycle 披露（不计入 D.1 性能口径）**：v2final routed per-record 周期是 latency-changed 的原始计数（canonical 10ns latency cuts/BIOS v2/独立 SDRAM harness，`cycle_equivalence=false`、`performance_eligible=false`），与 RTL 不逐周期等价；相对 baseline routed 记录，1000 条中 330 条原始计数更高（20 条 >5%，另有 1 条恰好 +5.0%，≥5% 共 21 条；最大 P1-MINI-25 +9.15%）。该口径只作代价披露，不用于性能收益结论；汇总与逐条来源见 `measurements/routed_gate_cycle_comparison.json`。

### 2.5 最终晋升状态

- `release-entry.json`：`status=PROMOTE`，`candidate_gate_1000=true`，`candidate_power=true`，`promote=true`；所有 gates true。
- `results.json`：CPU platform score 10/10（operator 3 + promotion 2 + attribution 2 + nano 2 + side_effects 1）。
- `promotion.json`：PROMOTE，父链 baseline cpu/p3 未变。

## 3. A 合规与可复现

- **A1**：SPEC/数值合同/工具链/硬件/测试版本绑定见 `version_binding.json`、`VERSION_BINDING.md`；A1.2/A1.3 case 覆盖见 `measurements/a1_cpu_case_coverage.json`。
- **A2**：四格 PASS（`measurements/a2_four_place_summary.json`），candidate routed 逐题来自 v2final routed weather console（`cpu_records_candidate_routed.jsonl`）。A2.4 协议四处 90 条见 `measurements/a24_cpu_protocol_qualification.json` 与 `logs/cpu_protocol_a24/`（四处各 90/90；routed 全部 90+90 条均附门级逐周期 exact replay）。
- **A3**：A3.1 12/12 tokens；A3.2 √5 开放问题答非所问（如实扣分 0/1）；v2 候选 RTL 原始日志现随包提供（`logs/open_q_sqrt5_v2_rtl_console.log`，1000 条 CPU records payload 0 mismatch；prompt_tokens=8，status=0 count=11，tokens `67,69,84,97,90,56,71,51,82,8,4`，与 `sources/experiments/p3-opt/nano_sqrt_results.json` host reference 一致；见 `measurements/a3_sqrt5_open_question_rtl.json`）；A3.3 不编造（答非所问非编造，依据原始回答）；A3.4 `a3_nano_interpretation.md`；A3.5 真实执行：v2 RTL 12/12 + v2final routed weather 1000 records + q00..q11 12/12 routed sessions PASS。该 √5 RTL 日志是 RTL 证据；其布线后门级 replay 已通过 `report/scripts/run_open_q_sqrt5_routed.sh` 完成（打包 v2final routed harness SHA `0a4cf6cb...`，148,733,116 cycles，exit=0，1000/1000 CPU records payload 0 mismatch，routed tokens `67,69,84,97,90,56,71,51,82,8,4` 与 RTL 完全一致；console SHA-256 `11e83dfb...`；汇总见 `measurements/a3_sqrt5_open_question_routed.json` 与 `fullsoc/sqrt5_routed_v2final_console.log`）。这消除 A3.5 对开放问题两处 token 复现的疑问，但 A3.2 仍因回答为天气模板而保持 0/1。
- **A4**：`verify_candidate_numbers.py`、`verify_all.py` 全 PASS（44/44 checks），新增 `report/scripts/verify_preregistration_chronology.py` 核验预注册 SHA/提交先后；CPU 25 bank/top 物理重建一键入口 `report/scripts/rebuild_candidate_nano_sw_physical.sh`（`check|bootstrap|rebuild|all`，内置 25 bank 源、top netlist/config、antenna/GDS/collect 脚本与工具检查，`check` 已实跑 PASS）；GPU 离线 workspace bundle 已随仓交付在 `sources/experiments/gpu-p3-opt/candidate_gpu_p3/evidence/offline_bundle/gpu_official_latency2_workspace_bundle.tar.gz`（759,102,796 bytes，SHA-256 `a8b8524c...d2166`），根 `reproduce_latest.sh --full` 可自动校验/解压并在缺工具时自动 bootstrap。一键复现见 `report/one_click_reproduce_cpu.sh`、`report/ONE_CLICK_REPRO.md`（根 `Dockerfile` 默认运行根 `reproduce_latest.sh`，一次完成 CPU 复现与 GPU staged/离线 bundle 校验）：从安装最小工具（python3/gcc/libc6-dev/libstdc++6）到证据校验、重编运行 C.1 host 实验、重放 v2 RTL q06 1000 records/Nano（与打包 console 逐字节一致）一次跑完，`--with-sqrt5` 可复现 A3 √5；实测完整日志见 `report/logs/one_click_repro.log`（含 `--with-sqrt5`，最终 `ALL CHECKS PASSED`）；根 `reproduce_latest.sh` 完整串联复跑日志 `report/logs/reproduce_latest_20261219.log`（CPU q06 RTL 重放 225,323 bytes SHA-256 `0a328b140a3de7a6edcec9370c13349a2d4c20656772c36a45e434ee51550263` 与打包 console 逐字节一致 + GPU staged 83/83，末行 `ALL LATEST CPU+GPU CHECKS PASSED (reproduce_latest.sh).`，EXIT=0）以及单独 CPU 一键复跑日志 `report/logs/cpu_one_click_rerun_20261219.log`（EXIT=0）均已随包；根 `reproduce_latest.sh --full-check` 串联环境/工具/final-view 检查日志 `report/logs/reproduce_latest_full_check_20261219.log`（CPU+GPU staged 全通过 + `environment check PASS`，EXIT=0）亦随包；根 `reproduce_latest.sh --full` 完整链实跑日志 `report/logs/reproduce_latest_full_20261220.log`（CPU 复现 + cleanroom PASS + GPU official 1/9–9/9 全链 + 83/83 校验，末行 `ALL LATEST CPU+GPU CHECKS PASSED`，`EXIT=0`）已随包；同时修复 `--full` 重跑幂等性（gate program 输出路径、`compile.log` 覆盖写、power30 缓存复用，见 `GPU/scripts/` 与 `evidence_manifest.json`）。另于 2026-12-20 在干净仓库快照 + 全新空 `HOME`/`TMPDIR` + `env -i` 最小环境下实跑 `bash reproduce_latest.sh --full`，一次通过 CPU `44/44` + GPU official 1/9–9/9 + `83/83`，末行 `ALL LATEST CPU+GPU CHECKS PASSED`，包装脚本 `EXIT=0`；原始日志 `report/logs/reproduce_latest_cleanroom_full_20261220.log`（1,187,465 bytes，SHA-256 `759d26d9...488c7`）与元数据 `report/logs/reproduce_latest_cleanroom_full_20261220.meta.txt`（说明 pinned EDA 工具由 cleanroom check 核验而非本次重新下载）。
  - **A4.2 补充**：`report/measurements/a4_input_seed_manifest.json` 现同时记录 1000 题 seeds 1..10 + input SHA、D.3 消融 q06 输入镜像 SHA `94d74347…`/seeds 1..10、Nano 12 题逐题 `image.bin` SHA（`nano12/result.json` 每条会话也写入 `input_sha256`/`input_image_sha256`/`seed=null`/`training_seed=1`）。
  - **A4.3 补充**：`physical/gds_manifest.json` 对应的 v2final GDS merge 原始日志已随包提供为 `report/logs/v2final_gds_top.log`（3,132 bytes，SHA-256 `68da4a9fcea1ad1b4a9251d9372afa0159b4c767185d2fe6c9a22626724fefad`，与 `release-entry.json` `top.gds.merge_log_sha256` 一致）；`report/evidence_index.json` 绑定全部文件 SHA。

## 4. B 报告

- **B1**：v2final 当前对象手算/STA/Elmore/αCV²f 见 `measurements/b1_handcalc.md`、`measurements/b1_v2final_summary.json`、`b1_logic_effort_vs_sta_v2final.csv`、`b1_elmore_vs_spef_v2final.csv`、`b1_power_alpha_cv2f_data_v2final.csv`、`sky130_cell_caps_v2final.json`（复现脚本 `scripts/make_b1_v2final_tables.py`）。v2final 关键结论：11 级逻辑努力手算 3.84 ns vs STA 数据路径 4.73 ns（低估 18.8%）；Elmore 0.9213 vs STA 连线 0.88 ns（+4.7%）；αCV²f 8.891 mW vs switching 42.84 mW（20.75%）；SPEF 59202 nets / 1117.7148 pF；report_power 动态 stdcell 168.44 mW。当前 v2final top setup/hold = +0.759638/+0.254039 ns。
- **B2.1**：原主改动历史预测缺失，不编造；两个真正预注册实验：`baseline_flags_on`（2026-12-16）与 v2 消融/功耗实验（2026-12-17，提交 `3afbbf4`），另有 C.2 单因素预注册（提交 `8a398d87`）。预测误差、区间证伪与偏差分析见 `measurements/b2_prediction_new_experiment.md`、`b2_v2_prediction_results.md`。这些实测前提交、含算式和预计值的预注册实验即 B2.1/B2.2 的可核对先预测证据；时间线/来源加固见 `measurements/b2_chronology_and_provenance.md`（明确原主改动预测缺失、不倒填；独立可核对的 git 先提交预注册为 v2 `3afbbf41` 与 C.2 `8a398d87`），并由 `scripts/verify_preregistration_chronology.py` 自动核验 SHA 与提交先后。仅面向未来重验的提前主指标记录见 `measurements/primary_metric_prospective_20261220.md`（不倒填 2026-12-16）。
- **B2.2**：可加模型预测误差大（−20.4%~+38.5%），证明源码×flags/布局强交互；v2 预测相对误差 ≤0.175%，但严格 ±2 cycles/±500 cycles 区间在部分变体被证伪，证明 BIOS 时序偏移也与布局交互。
- **B2.3**：方案取舍表见 `measurements/b2_tradeoffs.md`；candidate、candidate_cfu、candidate_nano_sw、nano-gain 的速度/面积/功耗/签核状态（含 candidate top area 8,938,110 um² 与 30-seed power 178.80 mW，CFU 只完成 RTL、物理/面积/功耗未做）并列比较；candidate_nano_sw 全部闭环后 PROMOTE。
- **B3**：v2final top 条件：sky130hd tt、25°C、1.8V、10 ns/100 MHz；B3.1 方程见 `measurements/b3_timing_equations.md`：setup `12.94 − 12.18 = +0.76 ns`（+0.759638 ns），hold `3.14 − 2.89 = +0.25 ns`（+0.254039 ns），与 v2final `logs/nanosw_v2final_6_finish.rpt` 和 `physical/top_physical_results.json` 一致；旧 10ns/12ns 数值仅作历史附录。
- **B4**：一表一论点；硬件周期/墙钟、RTL/routed gate、10ns/12ns 分开；来源与未完成项列出。

## 5. C 理解

- 原理、瓶颈、实验设计、反思迁移详见 `report_sections_b3_c.md`；P3 贡献总周期降幅主因，P3 算子 −41.8% vs Nano 会话 −24.25% 与预测一致；失败根因（UART IRQ level、sram_wrap 两 bug、bank03 route 7 stubborn violations）均保留分析。
- **C.1 格式/配置对照实验（host-only，2026-12-18）**：`measurements/c1_experiments/c1_experiment_summary.md` + `c1_experiment_results.json`（脚本 `run_c1_experiment.py`、`c1_host_harness.c`）。baseline host 对 golden output bits 1000/1000 一致；配置越界（P3 hidden/intermediate=32、rows=3、expert=2；P1/P2 page_size=2、k=5、rows=3、n=9、split=3 等）实测返回 `BAD_DESCRIPTOR`/`BAD_LENGTH`/`NUMERIC_ERROR`；格式变体 BF16 RNE→截断改变 **543/1000 条记录、3248 个输出值**（P1/P2/P3 160/193/190），Q5.11/Q22 变体在交付 1000 条上 0 变化（scale 分布未落边界）。
- **C.1 预注册 round 2（先预测再验证，2026-12-18）**：预测原件 `measurements/c1_experiments/c1_preregistration_round2.md`（SHA `360f67bd...`，预测后、运行前提交 `28a53b0`）预测 BF16 RNE→half-up 在 12320 个输出值中差异期望约 0.094、大概率 0 个，并预测 5 条定向 tie 单元测试；实测 5 条单元测试全中，但交付 1000 条中 **196 条记录、592 个输出值**改变（P1/P2/P3 20/2/174），定量预测被证伪；原因是固定点/power-of-two scale 产生大量精确 tie，均匀尾数假设失效，给出了格式差异可见性的适用范围边界。详见 `c1_experiment_summary.md` §3、`c1_experiment_results.json`。该实验不改 vpath/BIOS/ROM/A2/D 数据，不作为 RTL/目标执行证据。
- **C.2 预注册因果实验（先预测、再 RTL 实测，2026-12-18）**：预测原件 `measurements/c2_experiments/c2_preregistration.md`（SHA `e2d7bc46...`，预测后、构建/运行前提交 `8a398d8`）：只改 P3 scalar 编译开关（`P3_UNROLL=1/P3_SPLIT_GATE_UP=1` → `2/0`），预测 P3 动态指令 −9.5~−13.3%、P3 cycles 45,167→41,600~43,000、P1/P2 基本不变、Nano E2E 约 9,495,000。RTL 实测（同 v2 binary/q06 输入）：P3 指令 −11.29%、cycles 45,167.45→**41,516.96（−8.08%）** 命中主瓶颈模型；P1/P2 因 BIOS 布局/I-cache 分别 −3.13%/−4.53%（未预测到、指令数几乎不变）；Nano E2E **9,538,585（+0.086%）** 而非下降，因 Nano 走独立 `student_mini_native_nano.c` 对象、预注册前提错误；1000/1000 payload、11/11 tokens 一致。偏差已逐项解释并写入 `c2_experiment_summary.md`、`c2_experiment_results.json`、`logs/c2_fused_u2_console.log`；该辅助实验不替换 v2final 发布证据。

## 6. D 优化与开销

- **D.1**：逐题比值几何平均 **1.2769× (+27.69%)**（清单口径）；三算子均值比几何平均 1.2851× (+28.51%) 为辅助口径；均 ≥5%。
- **D.2**：全部门槛 PASS + PROMOTE，2/2；RTL 与 routed 四格全部算对（A2 four place 1000/1000），条件相同（sky130hd tt 25 °C 1.8 V 100 MHz）；RTL 整体几何 1.2851×；即使按 routed raw cycle 整体几何也为 1.1858×（P1/P2/P3 1.0386×/1.0268×/1.5703×），但 raw counters latency-changed 不作为正式性能口径。v2final 重新签核：setup +0.759638 ns / hold +0.254039 ns ≥ 0，DRC 0、antenna 0、PSM clean。
- **D.3**：五变体 v2 消融全部 1000 records/11 tokens 一致；`d3_ablation_results_v2.json`；v1 日志保留历史。
- **D.4**：Nano E2E −24.25%，2/2。三个时间均已报告；原主改动无独立事前主指标文件已如实披露（`measurements/b2_chronology_and_provenance.md` §3），2026-12-20 起面向未来重验的提前主指标选定见 `measurements/primary_metric_prospective_20261220.md`。
- **D.5**：v2final top/bank 面积、30-seed power/energy、traffic、fallback 齐全；详见 `measurements/d5_canonical_nanosw_top.json`、`power_activity_results.json`。RTL 1000 题无变慢；routed raw cycle 披露（330/1000 高于 baseline routed，20 条 >5%、≥5% 共 21 条，最大 +9.15%，latency-changed、非性能口径）见 `measurements/routed_gate_cycle_comparison.json`。

## 7. 无法补项（如实披露）

- B2.1 原主改动历史事前预测记录缺失，不编造；两预注册实验补证。
- A3.2 √5 回答“我无法获知实时天气”，答非所问，按 0/1。
- A4.1 一键复现已提供（`report/one_click_reproduce_cpu.sh` / 根 `Dockerfile` 运行根 `reproduce_latest.sh`，最小工具自动安装后一次完成 CPU 证据校验、C.1 host 实验与 v2 RTL q06 1000 records+Nano 重放，并接着执行 GPU staged 一键校验含原始逐条门级证据/seed/input 检查；`--with-sqrt5` 复现 A3 √5；实测日志 `report/logs/one_click_repro.log`）；CPU 25 bank/top 物理重建新增可执行一键入口 `report/scripts/rebuild_candidate_nano_sw_physical.sh`（`check`/`bootstrap`/`rebuild`/`all`，自动安装基础包并检查/提示 pinned ORFS/OpenROAD/Yosys/OpenRAM/PDK 依赖，`check` 已实跑通过）；GPU 完整 EDA official 链所需的 759,102,796-byte 离线 workspace bundle 已随包交付于 `GPU/evidence/offline_bundle/gpu_official_latency2_workspace_bundle.tar.gz`，`bash reproduce_latest.sh --full` 自动校验/解压（必要时 `--bundle` 覆盖）并自动 bootstrap 缺失工具；已在具备 full workspace 的环境实跑 `reproduce_latest.sh --full` 并保存完整日志 `report/logs/reproduce_latest_full_20261220.log`（STA + gate program + 1000×2 replay + Nano 12/12 + power + 83/83，`EXIT=0`）。
- 旧 v1canonical top/bank 物理对象及旧 v1 日志/功耗仅保留在 git 历史，不再驱动当前 release。
