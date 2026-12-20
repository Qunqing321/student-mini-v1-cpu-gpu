# CPU Nano 改动前预注册模板（B2.1 / D.4）

> 本文件是**模板，不是预注册记录**（`status=TEMPLATE_NOT_A_PREREGISTRATION`）。任何新的 CPU Nano 代码、固件、ROM、物理或时钟改动，在**第一次 build/run 之前**复制本模板为 `report/measurements/prereg_<change_id>_<date>.md` 和同名 `.json`，补齐所有 `<...>` 占位符并先提交 git；首次提交时间必须早于结果/日志提交时间，由 `report/scripts/verify_preregistration_chronology.py` 核对。不得倒填或把本模板当作历史预测。

## 1. 基本信息（必填）

- `change_id`: `<唯一改动 ID>`
- `base_commit`: `<40位 git commit SHA>`
- `created_local_date`: `<YYYY-MM-DD>`
- `change_description`: `<改了什么；影响的源码/固件/ROM/物理对象；不变量>`
- `no_backdating_disclosure`: 本文件为新建前瞻记录，不改变原始 2026-12-16/17 主改动缺少动手前预测/主指标预选的历史事实。

## 2. 主指标预选（D.4，先选定再动手）

- 候选若主要改 P3：主指标固定为 **P3 完整会话时间**（`full_session_cycles`，硬件周期；从会话开始到生成最后一个 token，RTL/布线后门级回放；墙钟和 SimX 周期不能替代）。
- 若未来主要改 P1 则主指标为首个 token 时间；若主要改 P2 则为每个 token 时间；无论选哪个，**三个时间都必须报告**。

## 3. 预测算式与预计数值（B2.1，必须先写）

```text
<写出预测模型与算式，例如：预计 cycles = 当前 cycles - 移除指令数 × 观测 cycles/instr>
baseline_full_session_cycles  = <数值>
predicted_candidate_cycles   = <算式 = 数值>
expected_reduction_percent   = 1 - predicted_candidate / baseline
```

| 指标（硬件 cycles） | baseline | 预测 candidate | 容差/范围 | 预测加速或降幅 |
|---|---:|---:|---:|---:|
| P1 首个 token（`first_token_cycles`） | `<...>` | `<...>` | `<...>` | `<...>` |
| P2 每个 token（`per_token_cycles`） | `<...>` | `<...>` | `<...>` | `<...>` |
| **P3 整次会话（主指标，`full_session_cycles`）** | `<...>` | `<...>` | `<...>` | `<...>` |

- 可证伪的正确性预测：`<12/12 冻结题 token exact；1000/1000 records；RTL 与 routed-gate token 一致；0 mismatch>`。

## 4. 比较条件与测量边界（必填）

- 模拟器/回放器、输入镜像 SHA、seeds、时钟/复位、计数口径与 baseline 相同；
- Nano 模型：11,344 参数冻结权重，`training_seed=1`，确定性推理（`seed=null`）；
- 写明 instrumented/uninstrumented、annotation、功耗/能量估计口径等边界；
- 结果记录文件（未来填写）：`nano12/result.json`、`fullsoc/nanosw10_uarthack_nano12_routed_summary.json`、`report/measurements/a2_four_place_summary.json`；填写 UTC 运行时间、结果提交 SHA 与 SHA-256 绑定。

## 5. 现有可对照的完整示例与门禁

- 已完成的前瞻 docs/evidence-only 预注册示例：`next_revision_prereg_20261220.md` / `.json`（状态 `PREREGISTERED_AWAITING_REVALIDATION`，`run_time_utc=null`）；
- 主指标预选说明：`primary_metric_prospective_20261220.md`；
- 自动核验：`python report/scripts/verify_preregistration_chronology.py` 必须显示预注册首次提交早于对应结果提交且历史未倒填。
