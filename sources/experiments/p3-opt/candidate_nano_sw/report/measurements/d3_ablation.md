# D.3 优化因果解释：消融对照（已完成）

目标：对 `candidate_nano_sw` 的改动逐项关闭，确认 P3 算子收益与 Nano E2E 收益来自哪里。

> **版本披露（2026-12-17）**：下表五个消融变体的日志是在 v1 BIOS（`45157020...`，12,420 words）下采集的，未随 candidate RTL/Nano12 主证据一起 rebind 到 v2（`ef145c32...`，12,428 words）。v1 与 v2 的 candidate P3/Nano 代码对象逐字节相同，仅 UART driver/BIOS 重链接不同；v2 重跑 `full_check` 为 P1 22,074.71 / P2 36,707.86 / P3 45,167.45 / Nano 9,530,424 cycles（与下表 full_check 差异 <0.01%，1000 records 与 11 tokens 完全一致）。因此消融结论仍成立，但表中数字明确属于 v1-BIOS 历史测量，不作为 v2 RTL 证据；见 `firmware_version_binding.md`。

## 实验条件

所有变体由同一 `build_candidate.py` 参数构建（同一 input image `7de13d49...`，同一 baseline inputs），
回放使用同一 VexRiscv boundary replay 二进制、同一 weather session 输入
（`D:\student-mini-v1-cpu-gpu-build\nanosw-nano12\q06`，天气会话），
逐条比较 1000 records 的 status/primitive/bits/selected 与 Nano 11 tokens。

## 消融结果

| 变体 | 改动说明 | BIOS words | P1 mean | P2 mean | P3 mean | Nano E2E | Nano vs baseline | records/tokens |
|---|---|---:|---:|---:|---:|---:|---:|---|
| baseline（release 数据） | frozen baseline | 12,558 | 24,506.2 | 40,836.5 | 77,619.5 | 12,581,881 | 0% | 基准 |
| `full_check` | 完整 `candidate_nano_sw`（candidate 3 源码 + `-O2` Nano + gc-sections） | 12,420 | 22,075.25 | 36,707.27 | 45,167.57 | 9,530,542 | **−24.25%** | 1000/1000，11 tokens 一致 |
| `p3_only` | 只保留 candidate `student_mini_scalar.c` + `operator_scalar.c`；Nano 源码回退 baseline；Makefile flags 仍为 candidate | 12,180 | 23,144.04 | 40,372.39 | 52,396.97 | 10,579,343 | −15.92% | 1000/1000，11 tokens 一致 |
| `nano_only` | 只保留 candidate `student_mini_native_nano.c`；P3/operator 源码回退 baseline；Makefile flags 仍为 candidate | 12,308 | 20,780.86 | 32,609.50 | 79,816.85 | 9,216,244 | **−26.75%** | 1000/1000，11 tokens 一致 |
| `flags_off` | candidate 三份源码不变，但去掉 Nano `-O2` 与 `-ffunction-sections -fdata-sections -Wl,--gc-sections` | 12,784 | 21,664.62 | 36,259.30 | 58,293.82 | 13,057,823 | **+3.78%（变慢）** | 1000/1000，11 tokens 一致 |
| `baseline_flags_on` | 三份源码全部回退 baseline，仅套用 candidate Makefile flags（B2.1 预注册预测实验） | 12,068 | 19,845.60 | 33,804.77 | 89,352.40 | 10,911,211 | −13.28% | 1000/1000，11 tokens 一致 |

正确性验证：`scripts/compare_ablation_correctness.py` 确认五个变体 1000 条 record payload（status/primitive/bits/selected）彼此 **0 mismatch**，Nano 11 tokens 完全一致。

## 因果分析

### 1. P3 operator 收益主要来自 P3 scalar + operator_scalar 源码改动
- baseline P3 mean 77,619.5 → `p3_only` 52,396.97（**1.481×，−32.5%**）
- `nano_only`（P3/operator 回退）P3 mean 79,816.85（0.973×，比 baseline 慢 2.8%）
- `flags_off`（源码保留但编译 flags 去掉）P3 mean 58,293.82（1.331×，−24.9%），说明 P3 源码本身已有大部分收益，flags 再贡献约 8 个百分点
- 完整 candidate P3 mean 45,167.57（1.718×，−41.8%）

### 2. Nano E2E 收益的决定性来源是 Nano expert 源码 + 编译 flags（Nano `-O2` + gc-sections）
- baseline 12,581,881 → `nano_only` 9,216,244（**−26.75%**）
- 完整 candidate → 9,530,542（−24.25%）；`nano_only` 比完整 candidate 还快 314,298 cycles（约 −3.3%）
- `p3_only`（Nano 源码回退）→ 10,579,343（−15.92%），仍因 flags/P3 共享代码有部分收益
- `flags_off`（相同三份 candidate 源码，但去掉 Nano `-O2`/gc-sections）→ **13,057,823（比 baseline 还慢 +3.78%）**
- 结论：**没有这些编译 flags，candidate 的 Nano 收益完全消失**；Nano expert 源码 + flags 是 Nano E2E 的主因，而 P3 scalar 的加入会因代码布局/取指与 Nano expert 发生交互（完整 candidate 比 `nano_only` 慢约 3.3%，但换来 P3 operator 1.718×）
- `baseline_flags_on` 进一步显示：仅给 baseline 源码加 flags 就能把 Nano 从 12,581,881 降到 10,911,211（−13.28%），但只解释了完整 candidate −24.25% 的一部分；同一 flags 下 baseline P3 为 89,352.4（比 baseline 慢 +15.1%），而 candidate 源码+flags 为 45,167.57，说明 P3 收益需要源码与 flags 交互，不是线性可加（B2.2 预测偏差见 `measurements/b2_prediction_new_experiment.md`）。

### 3. P1/P2 加速不是单一 P3 内核造成的
- `nano_only` P1 20,780.86 / P2 32,609.50 也很快（1.179×/1.252×），因为 `nano_only` 保留了 candidate Makefile 的 `-ffunction-sections -fdata-sections -Wl,--gc-sections` 与共享 `operator_scalar.c` 回退/布局影响
- `flags_off` P1 21,664.62 / P2 36,259.30 仍比 baseline 快（1.131×/1.126×），说明 `student_mini_scalar.c`/`operator_scalar.c` 源码与代码布局也有贡献
- 因此不能把 P1/P2 收益归因于单一因素；需要报告里区分“P3 kernel 专属收益”和“共享 operator/编译布局收益”

### 4. 总结论（对应 D.3）
- 因果机制与计数吻合，并且逐项关闭有实测数据：
  - 关闭 Nano expert/编译 flags：Nano E2E 从 −24.25% 变为 +3.78%（变慢），证明 flags + Nano expert 是主因
  - 关闭 P3 scalar/operator：P3 operator 从 1.718× 降到 0.973×，证明 P3 收益主要来自 P3 源码
  - 单独只开 Nano expert：Nano 达到 −26.75%，说明 full candidate 的 −24.25% 是保守值，代码布局存在取舍
- 所有变体 1000 records 与 11 Nano tokens 均一致，排除“靠改输入/少跑题/降精度”的解释。
- 新增 `baseline_flags_on` 显示源码 × flags 交互：仅 baseline 源码+flags 时 Nano −13.28% 但 P3 反而慢 15.1%，说明不能把各组件收益线性相加。

## 证据文件

- 各变体 console：`E:\candidate_nano_sw_report\ablations\<variant>\run_weather\console.log`
- 各变体 BIOS：`E:\candidate_nano_sw_report\ablations\<variant>\out\soc\software\bios\bios.bin`
- 汇总：`measurements/d3_ablation_results.json`、`measurements/d3_ablation_results.csv`
- 正确性比较：`scripts/compare_ablation_correctness.py`
- 解析脚本：`scripts/summarize_ablation.py`
- 回放脚本：`scripts/run_ablation_weather.sh`
