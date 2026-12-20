# GPU Nano 主指标预选：未来重验证的提前记录（2026-12-20）

## 不得倒填的历史披露

- 2026-12-15 构建/测量的主候选 `GPU-P3-A1-fast-rne-route-zero` 没有保存"动手前"的独立主指标选定文件；`D4_PRIMARY_METRIC.md` 首次进入 git 是 2026-12-19（`47acd42c`），晚于构建。
- 本文件是 **2026-12-20 新建、对之后任何 GPU Nano 重验证/重建生效** 的提前主指标选定记录，**不是** 2026-12-15 的历史预注册，不得被解释成倒填的旧记录。原历史缺失继续在 `D4_PRIMARY_METRIC.md` 和 `B2_PREDICTION_CHRONOLOGY.md` 如实披露。

## 未来 GPU Nano 重验证的主指标预选

- 适用对象：任何在 2026-12-20 之后从 `source/` 重新构建或重跑的 GPU Nano 候选（包括主候选复验、补充实验或新改动）。
- 选定规则（与清单一致）：候选主要改 P3，主指标固定为 **P3 完整会话时间**，即从会话开始到生成最后一个 token 的整次会话硬件周期数（`full_session_cycles`，RTL/门级硬件周期，不用墙钟时间或 SimX 功能模拟器周期替代）。
- 同时必须报告三个时间（同一输入/同一构建/同一测量边界）：
  1. P1 首个 token 时间（first-token latency，`first_token_cycles`）；
  2. P2 每个 token 时间（mean inter-token decode cycles，`per_token_cycles`）；
  3. P3 整次会话时间（`full_session_cycles`，主指标）。
- 比较条件：baseline 与 candidate 使用同一锁定 RTL/门级仿真器、同一冻结 Nano 输入镜像、同一时钟/复位与计数口径；加速比用主指标周期比 `baseline_full_session_cycles / candidate_full_session_cycles`（或等价"时间减少百分比"），至少 2% 才满足 D.4 满分档。
- 正确性前置：12 道冻结题 token 逐个一致，且给出 RTL 与布线后网表两处 token 记录；任何 bit/token 不等即失败，不进入速度计分。
- 测量边界：记录是否使用 observation-only `mcycle` 插桩（及对 baseline/candidate 使用相同插桩）、是否用 SimX 辅助，主指标与 D.4 结论以 RTL（或门级）硬件周期为准；墙钟只作参考不进指标。
- 本文件提交时间由 git 首次提交记录；对后续构建，要求本文件/其修订的首次提交时间早于对应新构建首条日志/结果提交时间（可用 `report/scripts/verify_preregistration_chronology.py` 核对）。
