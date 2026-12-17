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
- A3.5 routed gate：v2final weather 1000/1000 records、0 mismatch、11/11 tokens；q00..q11 12/12 sessions、12,000 records、0 payload mismatch、题目 tokens 全一致（`fullsoc/nanosw10_uarthack_verilator_summary.json`、`fullsoc/nanosw10_uarthack_nano12_routed_summary.json`）。
- 数值契约遵循 `SPEC.json`；版本绑定见 `version_binding.json` / `VERSION_BINDING.md`。

### 2.2 算子周期（v2 RTL，1000 题均值）

| Operator | Baseline | Candidate | Speedup |
|---|---:|---:|---:|
| P1 | 24,506.2 | 22,074.7 | 1.1101× |
| P2 | 40,836.5 | 36,707.9 | 1.1125× |
| P3 | 77,619.5 | 45,167.4 | 1.7185× |
| 几何平均 | | | **1.2851× (+28.51%)** |

逐题几何平均 1.2769× (+27.69%)；证据 `results.json`、`cpu_records_candidate.jsonl`、`d3_ablation_results_v2.json`。

### 2.3 NanoChat（P3 主指标：完整会话 E2E）

- baseline 12,581,881 cycles -> candidate **9,530,424 cycles（−24.25%）**；125.819 -> 95.304 ms @100 MHz
- 同会话 RTL baseline 12,077,850 -> 9,530,424（−21.09%）
- P1 first token 4,088,885 -> 3,118,971（−23.72%）；P2 decode 798,872.2 -> 641,119.9（−19.75%）
- tokens：`67,69,84,97,90,56,71,51,82,8,4`

### 2.4 物理与功耗（v2final）

- **top**：setup **+0.759638 ns**，hold **+0.254039 ns**，Fmax **108.22 MHz**，DRC **0**，antenna **0**，PSM `All shapes on net VDD/VSS are connected`；stdcells 270,258，area 8,939,200 µm²，GDS 400,808,406 bytes SHA `b1597800ffb1f673c32d2a146df4e53326165c07b7bc1fab73fc3a38f333e63e`，netlist SHA `bf20c2f478c4d75166674f5c43c8462cb06cd4bc954da990552443adeed1ac15`。
- **25 banks**：DRC 0 / antenna 0，min setup **+1.861 ns**，min hold **+3.129 ns**；全 12,800 words 功能 sweep 0 mismatch。
- **D.5 30-seed activity power**（v2final top+bank ODB，无 legacy bank 复用）：
  - P1 184.662 mW（baseline 180.297，2.42%）
  - P2 186.218 mW（3.00%）
  - P3 177.363 mW（-3.62%）
  - annotation min 98.6267%；OpenRAM analytical internal power 排除；能量 delta P1/P2/P3 -24.59/-24.49/-40.46%。
- **D.5 功耗披露**：v2final 重建后的瞬时平均功耗 P1/P2 比旧 baseline 高 +2.42%/+3.00%（均 <5% 晋升上限），P3 为 −3.62%；能量仍全部下降（−24.47%/−24.50%/−40.53%）；原因是新物理重建与实际 v2 workload 活动，旧 v1canonical 数据仅作历史对照。
- 流量（v2 RTL 1000 records）：cycles 47,585,882 -> 34,670,586（-27.14%），ibus -47.17%，dbus -7.51%，DMA 480 -> 480；面积 +0.27%（top），bank 面积 -2.67%；无约束回退。

### 2.5 最终晋升状态

- `release-entry.json`：`status=PROMOTE`，`candidate_gate_1000=true`，`candidate_power=true`，`promote=true`；所有 gates true。
- `results.json`：CPU platform score 10/10（operator 3 + promotion 2 + attribution 2 + nano 2 + side_effects 1）。
- `promotion.json`：PROMOTE，父链 baseline cpu/p3 未变。

## 3. A 合规与可复现

- **A1**：SPEC/数值合同/工具链/硬件/测试版本绑定见 `version_binding.json`、`VERSION_BINDING.md`；A1.2/A1.3 case 覆盖见 `measurements/a1_cpu_case_coverage.json`。
- **A2**：四格 PASS（`measurements/a2_four_place_summary.json`），candidate routed 逐题来自 v2final routed weather console（`cpu_records_candidate_routed.jsonl`）。
- **A3**：A3.1 12/12 tokens；A3.2 √5 开放问题答非所问（如实扣分 0/1）；A3.3 不编造；A3.4 `a3_nano_interpretation.md`；A3.5 真实执行：v2 RTL 12/12 + v2final routed weather 1000 records + q00..q11 12/12 routed sessions PASS。
- **A4**：`verify_candidate_numbers.py`、`verify_all.py` 全 PASS；`reproduce_candidate_nano_sw.sh` 提供校验与重建入口（完整从零安装仍受外部工具链镜像限制，A4.1 部分完成）；`evidence_index.json` 绑定全部文件 SHA。

## 4. B 报告

- **B1**：手算/STA/Elmore/αCV²f 方法与表见 `measurements/b1_handcalc.md`、`b1_logic_effort_vs_sta.csv`、`b1_elmore_vs_spef.csv`、`b1_power_alpha_cv2f_data.csv`。历史 10 ns v1canonical top 手算保留；当前 v2final top 的 setup/hold 已更新为 +0.759638/+0.254039 ns（见 physical/top_physical_results.json）。
- **B2.1**：原主改动历史预测缺失，不编造；两个真正预注册实验：`baseline_flags_on`（2026-12-16）与 v2 消融/功耗实验（2026-12-17，提交 `3afbbf4`）。预测误差、区间证伪与偏差分析见 `measurements/b2_prediction_new_experiment.md`、`b2_v2_prediction_results.md`。
- **B2.2**：可加模型预测误差大（−20.4%~+38.5%），证明源码×flags/布局强交互；v2 预测相对误差 ≤0.175%，但严格 ±2 cycles/±500 cycles 区间在部分变体被证伪，证明 BIOS 时序偏移也与布局交互。
- **B2.3**：方案取舍表见 `measurements/b2_tradeoffs.md`；candidate_nano_sw 相比 candidate/candidate_cfu 在物理可交付+软件收益+Nano 收益之间最均衡，全部闭环后 PROMOTE。
- **B3**：v2final top 条件：sky130hd tt、25°C、1.8V、10 ns/100 MHz；B1/B3 表保留为方法与历史路径分析，最终数值以 v2final `physical/top_physical_results.json` 与 `6_report` 为准。
- **B4**：一表一论点；硬件周期/墙钟、RTL/routed gate、10ns/12ns 分开；来源与未完成项列出。

## 5. C 理解

- 原理、瓶颈、实验设计、反思迁移详见 `report_sections_b3_c.md`；P3 贡献总周期降幅主因，P3 算子 −41.8% vs Nano 会话 −24.25% 与预测一致；失败根因（UART IRQ level、sram_wrap 两 bug、bank03 route 7 stubborn violations）均保留分析。

## 6. D 优化与开销

- **D.1**：几何平均 **1.2851× (+28.51%)**；逐题 1.2769×，≥5%。
- **D.2**：全部门槛 PASS + PROMOTE，2/2。
- **D.3**：五变体 v2 消融全部 1000 records/11 tokens 一致；`d3_ablation_results_v2.json`；v1 日志保留历史。
- **D.4**：Nano E2E −24.25%，2/2。
- **D.5**：v2final top/bank 面积、30-seed power/energy、traffic、fallback 齐全；详见 `measurements/d5_canonical_nanosw_top.json`、`power_activity_results.json`。

## 7. 无法补项（如实披露）

- B2.1 原主改动历史事前预测记录缺失，不编造；两预注册实验补证。
- A3.2 √5 回答“我无法获知实时天气”，答非所问，按 0/1。
- A4.1 从零安装一键全流程受外部 LiteX/VexRiscv/ORFS/OpenRAM 环境限制。
- 旧 v1canonical top/bank 物理对象及旧 v1 日志/功耗仅保留在 git 历史，不再驱动当前 release。
