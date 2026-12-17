# B2.1/B2.2 预注册实验 2：v2 BIOS UART-IRQ workaround 对 D.3 消融与 D.5 功耗的影响（先预测，再验证）

- 预测记录时间：2026-12-17 09:05:46 +08:00
- 实验名：`v2_uarthack_ablation_power_residual`
- 目的：原主改动的历史事前预测记录缺失且不可恢复，不事后编造；这是继 2026-12-16 `baseline_flags_on` 之后的第二个**先写下预测、再运行**的补充实验，用于 (1) 把 D.3 消融日志从 v1-BIOS 重绑到 v2-BIOS，(2) 把 D.5 power activity 窗口从 v1-BIOS trace 重绑到 v2-BIOS trace，并提前给出可证伪的定量预测。
- 预测时已知（只使用预测时刻之前已存在的数据）：
  - v1-BIOS D.3 五个变体天气回放实测（`report/measurements/d3_ablation_results.json`）
  - v2-BIOS `full_check` 候选 RTL 重跑实测（`nano12/q06-console.log`）：P1 22074.71 / P2 36707.86 / P3 45167.45 / Nano 9530424 cycles
  - 已构建的 v2 变体 BIOS：full_check 复用 `ef145c32...`；`p3_only` `b726db07...`；`nano_only` `d7b78428...`；`flags_off` `be22a433...`；`baseline_flags_on` `5bc430af...`。预测时这些变体的 v2 天气回放尚未运行。

## 预测模型与数值

v2 相对 v1 只改 BIOS 的 UART driver（`libbase/uart.o` + relink），P3/Nano 工作负载源码与 ROM 其余字节不变。采用“BIOS 时序偏移可加”模型：以已测 v2-v1 `full_check` 差值作为 BIOS 版本偏移，加到各消融变体 v1 实测上：

- `full_check` v2-v1 偏移：ΔP1=-0.54, ΔP2=+0.59, ΔP3=-0.12, ΔNano=-118 cycles
- 预测各变体 v2 天气回放：

| 变体 | P1 pred | P2 pred | P3 pred | Nano pred |
|---|---:|---:|---:|---:|
| `full_check` | 22074.71 | 36707.86 | 45167.45 | 9530424 |
| `p3_only` | 23143.50 | 40372.98 | 52396.85 | 10579225 |
| `nano_only` | 20780.32 | 32610.09 | 79816.73 | 9216126 |
| `flags_off` | 21664.08 | 36259.89 | 58293.70 | 13057705 |
| `baseline_flags_on` | 19845.06 | 33805.36 | 89352.28 | 10911093 |

- 方向/区间预测：
  1. 所有变体 v2 回放 1000 records 的 status/primitive/bits/selected 与 v1 及彼此 **0 mismatch**；Nano 11 tokens 完全一致。
  2. 算子均值变化应很小：各变体 P1/P2/P3 mean 相对 v1 变化绝对值预测 ≤ 2 cycles（与 full_check 的约 -0.5/+0.6/-0.1 cycles 同量级）；Nano E2E 变化预测绝对值 ≤ 500 cycles（full_check 实测 -118 cycles）。
  3. 若某变体偏差超过上述区间，说明 BIOS 时序偏移与源码/flags 存在交互，不能当作简单可加偏移；该偏差将按 B2.2 如实计入误差分析，不修改预测。

## D.5 power activity 预测

预测 v2-BIOS RTL trace 重放的 30 个 P1/P2/P3 窗口功耗：
- 30/30 窗口完成、output_mismatches 0；窗口长度与 v2 console counter 的 instrumentation 偏移仍在 0..128 cycles；
- 三个算子平均总功耗相对 v1 结果（P1 178.020 / P2 178.017 / P3 178.027 mW）变化 **< 0.05%**，能量变化 **< 0.1%**，SAIF annotation min 仍在约 **98.74%**；
- 若偏差更大，则检查是否由窗口起止 cycle 的小幅移动或 UART BIOS code 切换导致，并如实报告。

## 验证方式

- D.3：用 `/mnt/e/ablation_v2/<variant>/soc/software/bios/bios.bin` 生成 12,800-word padded `sim_rom.init`，在 `/mnt/e/ablation_v2/runs/<variant>` 用同一未改 `Vcpu_boundary_replay` RTL 二进制 + q06 输入回放；汇总五个 v2 console 到新的 `d3_ablation_results_v2.json/.csv`（保留 v1 文件作历史）。
- D.5：用 v2 BIOS RTL trace 生成 `port-trace-inputs.txt`，在全新工作目录重跑 routed-gate 30-window gatesim + OpenROAD power，生成 `power_activity_results_v2.json`；保留 v1 结果。
- 预测文件 SHA-256 在运行前记录到 `report/logs/b2_v2_preregistration.sha256`；执行日志时间戳应晚于本记录。
