# candidate_nano_sw 评分补充工作区

> 2026-12-15 更新：当前状态补充见 `STATUS_ADDENDUM.md`。旧 10 ns/12 ns 结论仍保留为历史；新 10×10 routed gate 回放正在后台运行，尚未完成，状态仍为 HOLD。

基线版本：`sources/experiments/p3-opt/candidate_nano_sw`（release id `cpu-p3-nano-sw`）

## 当前事实（不可改写为已通过）

- 全 SoC 物理：`PHYSICAL_PASS_ROUTED_GATE_FUNCTIONAL_FAIL`
  - 12 ns fullsoc: setup +0.071342 ns, hold +0.345554 ns, DRC 0, antenna 0, GDS 443,907,878 bytes
  - 10 ns top: setup +0.290046 ns, hold +0.202292 ns, DRC 0, antenna 0, GDS 400,973,334 bytes
- RTL 证据：1000/1000 records，12/12 Nano（RTL boundary replay，不是 routed gate）
- Routed gate：FAIL，0 UART bytes，网表不启动；`candidate_gate_1000=false`，`promote=false`，`status=HOLD`
- 根因：`student_mini_cpu_sram_32x1024` 是 provisional 同步 SRAM 适配器，读延迟与 RTL 异步 cache/regfile 不匹配

## 第一阶段完成状态

- 证据盘点：`evidence_index.json`、`evidence_map.md`
- 最终报告：`candidate_nano_sw_report.md`、`report_sections_b3_c.md`
- B1 手算：`measurements/b1_handcalc.md` + `b1_logic_effort_vs_sta.csv`、`b1_elmore_vs_spef.csv`、`b1_power_alpha_cv2f_data.csv`
- B2：`measurements/b2_tradeoffs.md`、`b2_predictions.md`（B2.1 无历史预测，如实记录）
- B3/B4/C：`measurements/b3_timing_equations.md`、`report_sections_b3_c.md`
- D.3 消融：`measurements/d3_ablation.md`、`d3_ablation_results.json`、`d3_ablation_results.csv`
  - full / p3_only / nano_only / flags_off 四组同 harness 实测，1000 records + 11 tokens 均一致
- A4：`scripts/verify_all.py`、`verify_candidate_numbers.py`（21/21 PASS）、`reproduce_candidate_nano_sw.sh`、`collect_evidence.py`
- 关键日志：`logs/`（含 nano q06 console、4 个消融 console 与 BIOS）

## 尚未完成/如实披露

- B2.1 无改动前预测记录，不编造
- A3.2 √5 答非所问，按清单扣分
- A4.1 完整从零安装的一键流程受外部工具链/镜像限制；当前提供可校验入口与重建命令
- D.2 / A2 优化后门级：routed gate FAIL，留待第 2 阶段（同步存储 RTL 适配/重签核）
- 第 2、3 阶段尚未开始

## 工作规则

1. routed gate 修通前，不修改仓库中的 `release-entry.json`、`release.json`、`data/candidates.json`。
2. 所有结论必须能指向工作包内真实文件；缺失的数据明确写“未找到/未测”，不得补猜。
3. Desktop `report.html` 的 C1 `cpu-p3-cfu-w8a8` 数据不得混入本候选。
4. 大文件（GDS/网表/SPEF/ODB）不复制，只记录原路径与 SHA-256。
5. 本目录先作为 E 盘工作区，交包前把定稿文件复制回：
   `D:\student-mini-v1-cpu-gpu\sources\experiments\p3-opt\candidate_nano_sw\report\`
