# candidate_nano_sw 评分补充工作区

> 2026-12-17 v2 firmware rebind：当前 RTL/Nano12/boundary 证据已重绑到 v2 BIOS（`ef145c32...`，12,428 words），12/12 sessions + 1000-record weather RTL 重放通过；D.3 消融/D.5 power activity 保留为 v1-BIOS 历史测量并已披露。详见 `measurements/firmware_version_binding.md`。

> 2026-12-17 更新：当前状态补充见 `STATUS_ADDENDUM.md` 与 `measurements/mapped5_fixed_gate_replay.md`。旧 fullsoc 失败已更正为 ad-hoc `sram_wrap` 接线 bug；修正后通用 mapped 网表全量回放 PASS（非 routed）；规范 10 ns `nanosw` routed gate 回放尚未完成，状态仍为 HOLD。

基线版本：`sources/experiments/p3-opt/candidate_nano_sw`（release id `cpu-p3-nano-sw`）

## 当前事实（不可改写为已通过）

- 全 SoC 物理：`PHYSICAL_PASS_ROUTED_GATE_FUNCTIONAL_FAIL`
  - 12 ns fullsoc: setup +0.071342 ns, hold +0.345554 ns, DRC 0, antenna 0, GDS 443,907,878 bytes
  - 10 ns top: setup +0.290046 ns, hold +0.202292 ns, DRC 0, antenna 0, GDS 400,973,334 bytes
- RTL 证据：1000/1000 records，12/12 Nano（RTL boundary replay，不是 routed gate）；baseline-routed 布局后网表逐题记录 1000/1000 payload exact 已提取（`cpu_records_baseline_routed.jsonl`，`measurements/a2_baseline_routed_evidence.md`）
- 修正后通用 mapped 网表全量回放：**PASS**（134,101,816 cycles，1000/1000 records，0 mismatch，11/11 weather Nano tokens；`is_routed_gate=false`）
- Routed gate：尚无完成 PASS 的 routed 1000 条日志；旧 fullsoc 网表失败，规范 10 ns `nanosw` 与旧 1 MHz `boundary-10` 回放仍在运行；`candidate_gate_1000=false`，`promote=false`，`status=HOLD`
- 根因更正：旧 fullsoc 失败来自 `sram_wrap` 两处 ad-hoc 接线 bug（截断 wdata、寄存后的读地址），不是同步 SRAM 宏读延迟本质不匹配

## 第一阶段完成状态

- 证据盘点：`evidence_index.json`、`evidence_map.md`
- 最终报告：`candidate_nano_sw_report.md`、`report_sections_b3_c.md`
- B1 手算：`measurements/b1_handcalc.md` + `b1_logic_effort_vs_sta.csv`、`b1_elmore_vs_spef.csv`、`b1_power_alpha_cv2f_data.csv`
- B2：`measurements/b2_tradeoffs.md`、`b2_predictions.md`（历史预测如实记录）；新增预注册实验 `measurements/b2_prediction_new_experiment.md`（先预测 `baseline_flags_on`，再回放验证并解释偏差）
- B3/B4/C：`measurements/b3_timing_equations.md`、`report_sections_b3_c.md`
- D.3 消融：`measurements/d3_ablation.md`、`d3_ablation_results.json`、`d3_ablation_results.csv`
  - full / p3_only / nano_only / flags_off / baseline_flags_on 五组同 harness 实测，1000 records + 11 tokens 均一致
- A4：`scripts/verify_all.py`、`verify_candidate_numbers.py`（21/21 PASS）、`reproduce_candidate_nano_sw.sh`、`collect_evidence.py`
- 关键日志：`logs/`（含 nano q06 console、4 个消融 console 与 BIOS）

## 尚未完成/如实披露

- B2.1 原主改动历史预测缺失如实记录、不编造；已新增 2026-12-16 先预测再验证的 `baseline_flags_on` 对照实验（`measurements/b2_prediction_new_experiment.md`）
- A3.2 √5 答非所问，按清单扣分
- A4.1 完整从零安装的一键流程受外部工具链/镜像限制；当前提供可校验入口与重建命令
- D.2 / A2 优化后门级：修正后通用 mapped 网表全量回放 PASS（非 routed）；规范 10 ns `nanosw` routed gate 回放尚未完成，完成后再签核
- 第 2、3 阶段尚未开始

## 工作规则

1. routed gate 修通前，不修改仓库中的 `release-entry.json`、`release.json`、`data/candidates.json`。
2. 所有结论必须能指向工作包内真实文件；缺失的数据明确写“未找到/未测”，不得补猜。
3. Desktop `report.html` 的 C1 `cpu-p3-cfu-w8a8` 数据不得混入本候选。
4. 大文件（GDS/网表/SPEF/ODB）不复制，只记录原路径与 SHA-256。
5. 本目录先作为 E 盘工作区，交包前把定稿文件复制回：
   `D:\student-mini-v1-cpu-gpu\sources\experiments\p3-opt\candidate_nano_sw\report\`

## 2026-12-18 v2final 完整物理闭环（最终状态）

- 新签核对象：v2final top netlist `bf20c2f478c4d75166674f5c43c8462cb06cd4bc954da990552443adeed1ac15`，GDS `b1597800ffb1f673c32d2a146df4e53326165c07b7bc1fab73fc3a38f333e63e`；25 个 v2final registered banks（300×300/met4/density 0.25）全部重做。
- 物理：top setup +0.759638 ns / hold +0.254039 ns / Fmax 108.22 MHz / DRC 0 / antenna 0 / PSM clean；banks 25/25 DRC 0、antenna 0、min setup +1.861 ns、min hold +3.129 ns；banks 功能 sweep 12,800 words 0 mismatch。
- 功能：v2final routed-gate weather 1000/1000 records、11/11 tokens；q00..q11 12/12 sessions、12,000 records、0 payload mismatch、tokens exact；A2 四格 PASS。
- D.5：v2final top+bank 30-seed activity power 30-record PASS；P1/P2/P3 184.662/186.218/177.363 mW；annotation min 98.6267%。
- Release：`status=PROMOTE`，全部 gates true，`promote=true`。旧 v1canonical top/bank 证据与旧 legacy bank power 披露被 v2final 完整闭环取代，旧文件只在 git 历史保留。