# D.3 优化因果解释：消融对照（已完成）

目标：对 `candidate_nano_sw` 的改动逐项关闭，确认 P3 算子收益与 Nano E2E 收益来自哪里。

> **2026-12-17 v2 重绑**：下表已更新为 **v2 UART-IRQ workaround BIOS**（`ef145c32...`，12,428 words）重跑结果；5 个变体均 1000/1000 records、payload 0 mismatch、11/11 tokens 一致（日志：`report/logs/ablation_v2_*_console.log` / `_bios.bin`）。v1-BIOS 历史结果保存在 `d3_ablation_results_v1.json/.csv` 与旧 `report/logs/ablation_*`（无 `_v2_`）日志中；v1/v2 差异与预注册预测对照见 `b2_v2_prediction_results.md`，最大相对误差 0.175%，但严格 ±2 cycles/±500 cycles 区间部分变体被证伪（BIOS 偏移与代码布局交互），payload/tokens 完全一致。


## 实验条件

所有变体由同一 `build_candidate.py` 参数构建（同一 input image `7de13d49...`，同一 baseline inputs），
回放使用同一 VexRiscv boundary replay 二进制、同一 weather session 输入
（`D:\student-mini-v1-cpu-gpu-build\nanosw-nano12\q06`，天气会话），
逐条比较 1000 records 的 status/primitive/bits/selected 与 Nano 11 tokens。

## 消融结果

| 变体 | 改动说明 | BIOS words | P1 mean | P2 mean | P3 mean | Nano E2E | Nano vs baseline | records/tokens |
|---|---|---:|---:|---:|---:|---:|---:|---|
| baseline（release 数据） | frozen baseline | 12,558 | 24,506.2 | 40,836.5 | 77,619.5 | 12,581,881 | 0% | 基准 |
| `full_check` | 完整 `candidate_nano_sw`（candidate 3 源码 + `-O2` Nano + gc-sections） | 12,428 | 22,074.71 | 36,707.86 | 45,167.45 | 9,530,424 | **−24.25%** | 1000/1000，11 tokens 一致 |
| `p3_only` | 只保留 candidate `student_mini_scalar.c` + `operator_scalar.c`；Nano 源码回退 baseline；Makefile flags 仍为 candidate | 12,188 | 23,143.29 | 40,372.01 | 52,400.78 | 10,575,856 | −15.94% | 1000/1000，11 tokens 一致 |
| `nano_only` | 只保留 candidate `student_mini_native_nano.c`；P3/operator 源码回退 baseline；Makefile flags 仍为 candidate | 12,316 | 20,776.78 | 32,595.24 | 79,956.12 | 9,218,161 | **−26.73%** | 1000/1000，11 tokens 一致 |
| `flags_off` | candidate 三份源码不变，但去掉 Nano `-O2` 与 `-ffunction-sections -fdata-sections -Wl,--gc-sections` | 12,792 | 21,654.83 | 36,245.99 | 58,320.28 | 13,057,905 | **+3.78%（变慢）** | 1000/1000，11 tokens 一致 |
| `baseline_flags_on` | 三份源码全部回退 baseline，仅套用 candidate Makefile flags（B2.1 预注册实验 1） | 12,076 | 19,844.40 | 33,804.68 | 89,366.72 | 10,911,729 | −13.27% | 1000/1000，11 tokens 一致 |

正确性验证：`scripts/compare_ablation_correctness.py` 确认五个变体 1000 条 record payload（status/primitive/bits/selected）彼此 **0 mismatch**，Nano 11 tokens 完全一致。

## 因果分析

### 1. P3 operator 收益主要来自 P3 scalar + operator_scalar 源码改动
- baseline P3 mean 77,619.5 → `p3_only` 52,400.78（**1.481×，−32.5%**）
- `nano_only`（P3/operator 回退）P3 mean 79,956.12（0.971×，比 baseline 慢 3.0%）
- `flags_off`（源码保留但编译 flags 去掉）P3 mean 58,320.28（1.331×，−24.9%），说明 P3 源码本身已有大部分收益，flags 再贡献约 8 个百分点
- 完整 candidate P3 mean 45,167.57（1.718×，−41.8%）

### 2. Nano E2E 收益的决定性来源是 Nano expert 源码 + 编译 flags（Nano `-O2` + gc-sections）
- baseline 12,581,881 → `nano_only` 9,218,161（**−26.73%**）
- 完整 candidate → 9,530,424（−24.25%）；`nano_only` 比完整 candidate 还快 312,263 cycles（约 −3.3%）
- `p3_only`（Nano 源码回退）→ 10,579,343（−15.92%），仍因 flags/P3 共享代码有部分收益
- `flags_off`（相同三份 candidate 源码，但去掉 Nano `-O2`/gc-sections）→ **13,057,905（比 baseline 还慢 +3.78%）**
- 结论：**没有这些编译 flags，candidate 的 Nano 收益完全消失**；Nano expert 源码 + flags 是 Nano E2E 的主因，而 P3 scalar 的加入会因代码布局/取指与 Nano expert 发生交互（完整 candidate 比 `nano_only` 慢约 3.3%，但换来 P3 operator 1.718×）
- `baseline_flags_on` 进一步显示：仅给 baseline 源码加 flags 就能把 Nano 从 12,581,881 降到 10,911,729（−13.27%），但只解释了完整 candidate −24.25% 的一部分；同一 flags 下 baseline P3 为 89,366.72（比 baseline 慢 +15.1%），而 candidate 源码+flags 为 45,167.45，说明 P3 收益需要源码与 flags 交互，不是线性可加（B2.2 预测偏差见 `measurements/b2_prediction_new_experiment.md` 与 `b2_v2_prediction_results.md`）。

### 3. P1/P2 加速不是单一 P3 内核造成的
- `nano_only` P1 20,776.78 / P2 32,595.24 也很快（1.179×/1.253×），因为 `nano_only` 保留了 candidate Makefile 的 `-ffunction-sections -fdata-sections -Wl,--gc-sections` 与共享 `operator_scalar.c` 回退/布局影响
- `flags_off` P1 21,654.83 / P2 36,245.99 仍比 baseline 快（1.132×/1.127×），说明 `student_mini_scalar.c`/`operator_scalar.c` 源码与代码布局也有贡献
- 因此不能把 P1/P2 收益归因于单一因素；需要报告里区分“P3 kernel 专属收益”和“共享 operator/编译布局收益”

### 4. 总结论（对应 D.3）
- 因果机制与计数吻合，并且逐项关闭有实测数据：
  - 关闭 Nano expert/编译 flags：Nano E2E 从 −24.25% 变为 +3.78%（变慢），证明 flags + Nano expert 是主因
  - 关闭 P3 scalar/operator：P3 operator 从 1.718× 降到 0.973×，证明 P3 收益主要来自 P3 源码
  - 单独只开 Nano expert：Nano 达到 −26.73%，说明 full candidate 的 −24.25% 是保守值，代码布局存在取舍
- 所有变体 1000 records 与 11 Nano tokens 均一致，排除“靠改输入/少跑题/降精度”的解释。
- 新增 `baseline_flags_on` 显示源码 × flags 交互：仅 baseline 源码+flags 时 Nano −13.27% 但 P3 反而慢 15.1%，说明不能把各组件收益线性相加。

## 证据文件

- 各变体 console：`E:\candidate_nano_sw_report\ablations\<variant>\run_weather\console.log`
- v2 各变体 console/BIOS：`report/logs/ablation_v2_<variant>_console.log`、`ablation_v2_<variant>_bios.bin`；v1 历史：`report/logs/ablation_<variant>_console.log` / `_bios.bin`
- 汇总：`measurements/d3_ablation_results.json`、`measurements/d3_ablation_results.csv`
- 正确性比较：`scripts/compare_ablation_correctness.py`
- 解析脚本：`scripts/summarize_ablation.py`
- 回放脚本：`scripts/run_ablation_weather.sh`
