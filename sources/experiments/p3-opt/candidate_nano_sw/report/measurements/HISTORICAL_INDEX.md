# 历史归档索引（v2final 闭环前）

以下文件是 v2final 最终闭环前的过程记录/中间失败状态，均已被 2026-12-18 v2final 取代；其中出现的 `HOLD` / `FAIL` / `in-progress` / `pending` 只描述当时状态，不代表当前交付。

- `phase2_*.md/.json`：旧 fullsoc / phase2 trace replay 中间状态
- `routed10_*.md/.json/.csv/.rpt/.log`：旧 1 MHz boundary-10 routed flopmap 尝试
- `CORRECTION.md`、`../STATUS_ADDENDUM.md`：时间线历史记录（开头已注明最终状态）
- `logs/` 中 v1 BIOS 消融日志：仅历史对照，最终 D.3 使用 `ablation_v2_*`
- `measurements/d3_ablation_results_v1.*`：v1-BIOS 历史结果，最终 D.3 使用 `d3_ablation_results_v2.json`
- 旧 v1canonical/old fullsoc 手算文件：`b1_logic_effort_vs_sta.csv`、`b1_elmore_vs_spef.csv`、`b1_power_alpha_cv2f_data.csv`、`b1_elmore_spef_raw.json`、`sta_paths.json`、`sta_path_stages.csv`、`sky130_cell_caps.json`、`spef_cap_totals.json`（最终 B1 使用 `*_v2final.*` 与 `b1_v2final_summary.json`；最终 B3.1 使用 `b3_timing_equations.md` 的 v2final 数值）

当前最终证据：`../candidate_nano_sw_report.md`、`../evidence_map.md`、`a2_four_place_summary.json`、`d3_ablation_results_v2.json`、`d5_canonical_nanosw_top.json`、`routed_gate_cycle_comparison.json`。
