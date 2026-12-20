# student-mini-v1 CPU + GPU 最终整合工作包（NanoChat 小模型设计课程）

本目录是根据课程交付要求整合的**单一工作包**：**一份统一报告 `REPORT.md` + 一个可校验工作包（代码、脚本、结果、日志、物理/功耗证据）**。
当前状态以本文件、`REPORT.md`、`release.json`、`PACKAGE.json`、`checklist-evidence.json` 为准。

## 当前权威状态（2026-12-20）

| 组件 | 状态 | 入口 |
|---|---|---|
| baseline（交付原始六个 baseline 算子） | 六个 baseline PASS；baseline 原始数据/物理/功耗保留并校验 | `history/baseline/release.json`（历史描述 `PARTIAL_NOT_RELEASED`，不代表当前包状态）、`data/`、`physical/cpu/`、`physical/gpu/`、`power/` |
| CPU 最新候选 `cpu-p3-nano-sw`（v2final 完整物理闭环） | **PROMOTE**；RTL 1000/1000、四处 A2 各 1000/1000、Nano 12/12、routed gate 1000+12/12；v2final setup +0.759638 ns / hold +0.254039 ns / DRC 0 / antenna 0；D.1 逐题几何 **1.276881×（+27.69%）** | `sources/experiments/p3-opt/candidate_nano_sw/`（`release-entry.json`、`results.json`、`report/candidate_nano_sw_report.md`、`report/report_sections_b3_c.md`） |
| GPU 最新候选 `GPU-P3-A1-fast-rne-route-zero`（official latency-2） | **PROMOTE**；RTL 1000/1000、official latency-2 gate replay 2000/2000 exact、Nano RTL/gate 12/12；full-chip setup +0.020 ns / hold +0.055 ns / DRC 0 / antenna 0；D.1 逐题几何 **1.257410×（+25.74%）** | `sources/experiments/gpu-p3-opt/candidate_gpu_p3/`（`release-entry.json`、`results.json`、`report/GPU_REPORT.md`、`evidence/official_latency2_evidence/`） |
| 新增 v2final 物理对象 | top + 25 bank 的 `6_final.v.gz/.spef.gz/.def.gz/.sdc`，哈希与候选结果 JSON 一致（79 项核对 problem_count=0） | `physical/cpu-v2final/`、`SHA256SUMS.json`、`verify_v2final_artifacts.py` |

> 统一报告 `REPORT.md` 按清单 A/B/C/D 逐项给出证据定位（48 个检查点表）；机器可读映射见 `checklist-evidence.json`。
> 如实披露：CPU 与 GPU 的 √5 开放问题均返回天气模板（A3.2 按清单应记 0/1）；原主改动缺少历史 timestamped 事前预测/主指标文件（B2.1/D.4 已披露，不编造不倒填）；CPU v2final GDS/ODB 未随包（SHA 已记录）；GPU power 排除 OpenRAM internal_power；旧 latency-3 / v1canonical / baseline `report.html` 仅作历史，归档在 `history/baseline/`。
> **评审口径补充（2026-12-20）**：B2.1 的 2 分依据是实测前提交的补充预注册（含算式与预计数值：CPU `3afbbf41` < 结果 `bb089dd8`、`8a398d87` < 结果 `4f4befac`，GPU `e697dcdf` < 运行；复核 `python provenance/verify_b2_d4_bundle.py` 当前 PASS），原主改动缺少历史 timestamped 事前预测/主指标文件仍如实披露、不倒填。D.4 主指标按清单规则分别取 CPU/GPU 的 P3 full session E2E，并同时列出三个时间。GPU D.1 主口径使用匹配重跑 RTL 基线（总 164,373,973 cycles，ordinal 0 = 95,699；1.257410× / +25.74%），交付 `data/records/gpu.jsonl` 为更早构建对象（总 179,371,840 cycles，ordinal 0 = 104,582）；配同一候选板为 1.367306×（+36.73%），详见 `sources/experiments/gpu-p3-opt/candidate_gpu_p3/report/GPU_REPORT.md` §4.3。

## 目录导览

```text
REPORT.md                     统一主报告（A/B/C/D + 48 检查点证据表）
PACKAGE.json                  整合包元数据（组件/版本/门禁/披露/校验入口）
release.json                  顶层发布状态（baseline + 两个 PROMOTE）
checklist-evidence.json       48 检查点机器可读证据映射
MANIFEST.sha256               全包文件哈希清单
verify_package.py             顶层总校验（清单/路径/数字一致性/子校验）
verify_release.py             baseline 数据/证据完整性校验（已适配历史描述路径）
reproduce_latest.sh           CPU + GPU 一键复现入口
Dockerfile                    最小环境一键复现
SPEC.json, data/              课程 SPEC、冻结 golden、baseline 记录、Nano 会话
physical/, power/             baseline 物理实现与功耗证据；physical/cpu-v2final/ 为新增 CPU v2final 物理文件
sources/                      原始交付源码/脚本，以及两个最新候选完整目录
history/baseline/             根目录旧 baseline README/release/report/candidates 归档
```

## 校验与复现

```bash
# 1) 顶层总校验（Python 3 标准库，无需 EDA）
python verify_package.py

# 1b) B2.1/D.4 预注册时间线离线复核（过滤 git bundle，需本机 git）
python provenance/verify_b2_d4_bundle.py

# 2) baseline 原始记录 / golden / 物理功耗哈希
python verify_release.py

# 3) CPU 最新候选（44 项校验 + 数字校验 + 预注册时间线）
python sources/experiments/p3-opt/candidate_nano_sw/report/scripts/verify_all.py
python sources/experiments/p3-opt/candidate_nano_sw/report/scripts/verify_candidate_numbers.py
python sources/experiments/p3-opt/candidate_nano_sw/report/scripts/verify_preregistration_chronology.py
python physical/cpu-v2final/verify_v2final_artifacts.py

# 4) GPU 最新候选（staged 校验 83 项）
python sources/experiments/gpu-p3-opt/candidate_gpu_p3/verify_staging.py
python sources/experiments/gpu-p3-opt/candidate_gpu_p3/scripts/verify_gpu_deliverables_staged.py

# 5) 一键复现入口（推荐在 WSL/Linux 下执行）
bash reproduce_latest.sh --full-check       # CPU 一键 + GPU staged + 环境检查
GPU_FULL_CHAIN=0 bash reproduce_latest.sh   # 快速 staged 验证（不触发多小时 EDA 链）
bash reproduce_latest.sh --full             # 完整 CPU + GPU official latency-2 链（需固定工具/离线 bundle 水合）
```

- 离线 GPU workspace bundle 随包提供 9 个 <100 MB 分片：`sources/experiments/gpu-p3-opt/candidate_gpu_p3/evidence/offline_bundle/parts/`；`gpu_offline_bundle.py ensure` / `one_click_reproduce_gpu.sh` / `reproduce_latest.sh` 自动重组并校验（759,102,796 bytes，SHA-256 `a8b8524c...d2166`）。
- pinned OpenROAD/OpenSTA deb 随包提供：`vendor/openroad_26Q2-1164-g08f67ee5ec_amd64.deb`（63,800,256 bytes，SHA-256 `f3f1eeaa...168a3`）；`--full` 一键链自动导出 `OPENROAD_DEB` 并在 apt 干净机安装其运行库依赖，`cleanroom_bootstrap.sh` 也内置同一回退（见 `vendor/README.md`）。
- 完整实跑日志：`sources/experiments/p3-opt/candidate_nano_sw/report/logs/reproduce_latest_default_full_20261220.log`（CPU 44/44 + GPU official 1/9–9/9 + 83/83，EXIT=0）。
- 本整合包内的快速端到端实跑日志：`logs/reproduce_latest_staged_integrated_20261220.log`（`GPU_FULL_CHAIN=0`，CPU 44/44 + C.1 host 重编 + q06 RTL 重放 byte-identical + GPU staged 83/83 + 离线 bundle 9 片拼装哈希 PASS，`ALL LATEST CPU+GPU CHECKS PASSED`）；各项校验日志见 `logs/baseline_verify_release.log`、`logs/cpu_verify_all.log`、`logs/cpu_verify_candidate_numbers.log`、`logs/cpu_v2final_artifacts_verify.log`、`logs/gpu_verify_staging.log`、`logs/gpu_verify_deliverables_83.log`、`logs/package_verify.log`。

## 口径提醒

- CPU D.1 主口径是逐题比值几何平均 **1.276881×（+27.69%）**；1.2851× 是三算子均值比的几何平均（辅助口径）。
- GPU D.1 主口径是逐题几何平均 **1.257410×（+25.74%）**；1.403259× 是算术平均（辅助统计，非清单口径）。
- CPU Nano P3 full session 同时给出 established baseline −24.25% 与 same-session RTL −21.09%；GPU 主指标 P3 full session q00 +40.31%。
- 所有历史/被取代材料（`*_HISTORY.md`、`HISTORICAL_INDEX.md`、旧 latency-3、旧 v1canonical、旧 baseline 文档）仅作对照，不参与当前评分口径。
