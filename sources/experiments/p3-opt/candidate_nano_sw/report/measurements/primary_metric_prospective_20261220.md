# CPU Nano 主指标预选：未来重建/重验的提前记录（2026-12-20）

## 不得倒填的历史披露

- 2026-12-16/17 完成的原始主候选 `candidate_nano_sw`（v2final，P3 scalar + Nano expert 固件/ROM 与 v2final 物理重建）**没有**保存“动手前”的独立主指标选定文件；`b2_chronology_and_provenance.md` §3 已如实披露，本文件不改变该历史事实，也不得被解释为 2026-12-16 的旧记录。
- 本文件是 **2026-12-20 新建、对之后任何 CPU Nano 重建/重验/新候选生效** 的提前主指标选定记录；首次提交时间由 git 记录，不补造更早时间戳。
- 原始主改动的历史事前预测缺失同样继续如实披露；B2.1 的可核对先预测证据以 `b2_v2_preregistration.md`、`c2_experiments/c2_preregistration.md` 等在实测前提交的预注册实验为准，不把本文件当作历史预测。

## 未来 CPU Nano 重建/重验的主指标预选

- 适用对象：任何在 2026-12-20 之后由 `candidate_nano_sw` 源码或等价 vpath/BIOS 重新构建或重跑的 CPU Nano 候选（包括主候选复验、补充实验或新改动）。
- 选定规则（与清单一致）：候选主要改 P3 时，主指标固定为 **P3 完整会话时间**，即从会话开始到生成最后一个 token 的整次会话硬件周期数（`full_session_cycles`，RTL/布线后门级硬件周期，不用墙钟时间替代）。
- 同时必须报告三个时间（同一输入/同一构建/同一测量边界）：
  1. P1 首个 token 时间（first-token latency，`first_token_cycles`）；
  2. P2 每个 token 时间（mean inter-token decode cycles，`per_token_cycles`）；
  3. P3 整次会话时间（`full_session_cycles`，主指标）。
- 比较条件：baseline 与 candidate 使用同一锁定 RTL/门级回放器、同一冻结 Nano 输入镜像、同一时钟/复位与计数口径；加速比用主指标周期比 `baseline_full_session_cycles / candidate_full_session_cycles`（或等价时间降幅百分比），至少 2% 才满足 D.4 满分档。
- 正确性前提：12 道冻结题 token 逐个一致，且给出 RTL 与布线后网表两处 token 记录（含开放问题则另列）；任何 bit/token 不等即失败，不进入速度计分。
- 测量边界：记录是否使用 observation-only `mcycle` 插桩（baseline/candidate 使用相同插桩）、墙钟仅作调度元数据不计入主指标；功耗/能量若为估计值需标注估计依据。
- 本文件提交时间由 git 首次提交记录；对后续构建，要求本文件（或其修订）的首次提交时间早于对应新构建首条日志/结果提交时间（可由 `scripts/verify_preregistration_chronology.py` 扩展核对）。

## 2026-12-20 加固核验（机器可核对；不改变上述不追溯披露）

- 审计清单：`report/measurements/b2_d4_hardening_audit.json`（生成脚本 `report/scripts/build_b2_d4_hardening_audit.py`，`status=PASS`）；校验日志：`report/logs/preregistration_chronology_verify.log`（`summary: PASS`）。
- 审计明确记录 `historical_original_main_change.primary_metric_preselection_preserved_before_build = false`，即原主改动没有构建前独立主指标选定文件，本文件不把未来记录倒填为历史记录。
- 现有 D.4 三个时间（仅复述 `results.json`/`nano12/result.json` 已报告值，不是新测量）：P3 完整会话 12,581,881 → 9,530,424 cycles（-24.25%，主指标）；P1 首个 token 4,088,885 → 3,118,971（-23.72%）；P2 每 token 798,872.2 → 641,119.9（-19.75%）。
- 对本文件适用对象的强制流程（2026-12-20 起）：先提交本主指标选定记录（或修订），再构建/运行；并提交改动前预测（算式与预计数值）；二者首次 git 提交时间须早于对应新构建首条日志/结果提交，由 `verify_preregistration_chronology.py` 检查。
