# student-mini-v1-cpu-gpu：CPU + GPU 课程最小 baseline 工作包

> **最新交付状态（先看这里，避免误读旧 baseline）**
> - **CPU 优化候选**：`sources/experiments/p3-opt/candidate_nano_sw` 为 **`PROMOTE`**（v2final；A2 四格 + 11,344 参数 Nano RTL/网表 + D.3/D.5 闭环），以该目录 `release-entry.json`、`results.json`、`report/candidate_nano_sw_report.md` 为准。
> - **GPU 优化候选（最新，官方 latency-2，2026-12-19）**：`sources/experiments/gpu-p3-opt/candidate_gpu_p3` 为 **`PROMOTE`**，以该目录 `release-entry.json`、`results.json`、`version_binding.json`、`report/GPU_REPORT.md` 为准；含 full-chip 10 ns STA setup +0.020/hold +0.055 ns、1000×2 门级重放 2000/2000 exact、Nano 12/12 门级重放、全芯片功耗、`evidence/raw/` 逐题原始记录日志、`scripts/` 脚本归档与 `evidence/logs/official_reproduce_20261219.log`（官方链 1/9–9/9 完整运行，83 检查，`EXIT=0`）。
> - **一键入口**：`bash reproduce_latest.sh` 默认 `GPU_FULL_CHAIN=auto`（CPU + GPU；检测到 canonical 完整 workspace 或**随包交付的离线 workspace bundle**（`sources/experiments/gpu-p3-opt/candidate_gpu_p3/evidence/offline_bundle/parts/` 下 9 个 <100MB 分片，`gpu_offline_bundle.py ensure`/一键脚本自动重组成 `gpu_official_latency2_workspace_bundle.tar.gz`，759,102,796 bytes，SHA-256 `a8b8524c...d2166`）时自动校验/解压并执行 cleanroom check/bootstrap + official latency-2 全链，再执行 staged 校验；`--full` 强制完整链；缺 pinned 工具时默认自动 `bootstrap --install-system`，`GPU_BOOTSTRAP=0` 可禁用）；GPU 单独 `python sources/experiments/gpu-p3-opt/candidate_gpu_p3/verify_staging.py` / `bash sources/experiments/gpu-p3-opt/candidate_gpu_p3/one_click_reproduce_gpu.sh`；CPU 单独 `bash sources/experiments/p3-opt/candidate_nano_sw/report/one_click_reproduce_cpu.sh`（`--with-sqrt5` 可复现 √5，或根 `Dockerfile`）；CPU 25 bank/top 物理重建一键入口 `bash sources/experiments/p3-opt/candidate_nano_sw/report/scripts/rebuild_candidate_nano_sw_physical.sh check|bootstrap|rebuild|all`（随包 25 bank 源/top 配置/collect 脚本，`check` 已验证 PASS）；CPU √5 开放问题布线后门级 replay 入口 `bash sources/experiments/p3-opt/candidate_nano_sw/report/scripts/run_open_q_sqrt5_routed.sh`；B2.1/D.4 预注册与主指标时间线加固见 `CPU/report/measurements/b2_chronology_and_provenance.md`、`GPU/evidence/b2_preregistration/primary_metric_prospective_20261220.md` 与 `CPU/report/scripts/verify_preregistration_chronology.py`。
> - **注意**：本文件其余内容、根 `release.json` / `report.html` / `data/candidates.json` 仍是 **baseline 工作包**（`PARTIAL_NOT_RELEASED`，candidate 表为 `NOT_RUN`），不代表最新候选状态；根 `verify_release.py` 的 `problem_count=0` 只校验 baseline 包完整性。

> **说明**：本文件、根目录 `release.json` / `report.html` 描述的是 **baseline 工作包**（`status=PARTIAL_NOT_RELEASED`）。CPU 优化候选（`sources/experiments/p3-opt/candidate_nano_sw`）的最终交付状态为 `PROMOTE`，以 `sources/experiments/p3-opt/candidate_nano_sw/release-entry.json`、`results.json` 和 `report/CPU_SCORECARD.md` 为准；根 `verify_release.py` 的 `problem_count=0` 只校验 baseline 包完整性。
> **最新 CPU+GPU 一键复现（推荐）**：`bash reproduce_latest.sh`（默认自动完整链：CPU candidate_nano_sw v2final + GPU candidate_gpu_p3 官方 latency-2；完整实跑日志 `sources/experiments/p3-opt/candidate_nano_sw/report/logs/reproduce_latest_default_full_20261220.log`）；CPU 单独入口 `bash sources/experiments/p3-opt/candidate_nano_sw/report/one_click_reproduce_cpu.sh`（`--with-sqrt5` 可复现 √5 日志；或根 `Dockerfile`；详见 `report/ONE_CLICK_REPRO.md`）；GPU 单独入口 `bash sources/experiments/gpu-p3-opt/candidate_gpu_p3/one_click_reproduce_gpu.sh`（含 `scripts/` 脚本归档、`evidence/raw/` 逐题 RTL board/Nano 原始记录日志与 83 项 staged 校验器）。
>
> **GPU 优化候选（最新）**：`sources/experiments/gpu-p3-opt/candidate_gpu_p3` 已同步为 **`PROMOTE`**，以该目录 `release-entry.json`、`results.json`、`version_binding.json`、`report/GPU_REPORT.md` 为准；含官方 latency-2 完整 1000×2 门级重放、Nano 12/12 门级重放、全芯片功耗、B2/D4 说明文档和实际运行日志 `evidence/logs/`。校验入口：`python sources/experiments/gpu-p3-opt/candidate_gpu_p3/verify_staging.py`。根 `data/candidates.json` 仍是 baseline 的 `NOT_RUN` 记录，不代表候选状态。

本包是 `student-mini-v1` 中 **CPU + GPU** 课程（`SPEC.json` 的 route B）的白名单交付：
CPU（VexRiscv RV32IM）与 GPU（Vortex）× P1/P2/P3 共 **六个 baseline** 的全部输入、golden、实际执行结果、
逐元素差值、事件、**两份物理实现**证据（CPU 顶层 + 25 个硬化 ROM bank；GPU 层次化实现 = 顶层 + 4 个硬化象限
block q0_LL/q1_LR/q2_UL/q3_UR，时序以拼装后网表的全芯片 STA 签核，附分区）、逐 seed 功耗、CPU 与 GPU 的
NanoChat 会话、受限资源运行记录和 SPEC。

**专用加速器不属于本课程。** 加速器 P1/P2/P3 的 baseline、物理实现、功耗和 NanoChat 会话属于另一门
**CPU + 专用加速器** 课程（route A），在该课程的工作包中交付；本包中加速器既不是“缺失”，也不是“PASS”。

**发布状态以 `release.json` 为准**（`COMPLETE` 或 `PARTIAL_NOT_RELEASED`，列出每个发布门、
`course`（包含的平台与实现）以及 `disclosures`（全部 HOLD 与披露事项及其真实原因））。
一小时目标的计时起点、实际耗时与是否达成写在 `release.json` 的 `one_hour` 中；该目标**未达成**，如实报告。

## 查看

- 打开 `report.html`（离线单文件，无需网络）：六个 baseline 汇总 → 每个 case → 每个 seed 的输入、
  golden 位模式/数值、actual 位模式/数值、signed delta、事件证据与计数器。
- 原始数据：`data/records/{cpu,gpu}.jsonl`、`data/arrays/{cpu,gpu}.npz`、
  `data/summary/*.csv`（case、baseline、逐 seed 功耗）、`data/golden/vectors.jsonl`（冻结输入与 golden）。
- 物理实现：`physical/cpu/top`、`physical/cpu/rom-bank-00..24`；`physical/gpu/top`、
  `physical/gpu/vortex_physical_top_q0..q3`（4 个象限 block；以 `--eco-from` 续跑的 block 附 `eco-from/` 前序运行与
  `eco-context/` 芯片时序上下文 SDC）、`physical/gpu/fullchip-sta`、`physical/gpu/partition`。
- 四层候选结构：`data/candidates.json`（runtime/algorithm/microarchitecture/physical，全部 `NOT_RUN`，无 PROMOTE）。
- NanoChat：`data/nano/sessions.json`（12 个冻结测试问题 × CPU/GPU，逐 token 对比），`data/nano/model-card.json`（模型卡）。
- 资源：`data/resources/`（每个受限任务的 guard 记录：2 vCPU / 8 GiB、峰值内存、耗时；`resource-measurements.json`
  为软件依赖与重建临时空间的单独实测）。

## 校验（无需 EDA 工具，仅需 Python 3 标准库）

```bash
python3 verify_release.py
```

它逐文件核对 `MANIFEST.sha256` 与 `evidence-index.json`（含 gzip 前 SHA-256 及功耗记录与网表/SPEF 的绑定，
GPU 功耗记录同时绑定顶层与每个 block 的网表/SPEF），并从原始 BF16 位模式独立重新比较每条记录与 golden；
课程包只检查本课程平台，并确认不含被排除平台的记录。

## 内容边界

- 功耗：SKY130HD tt 25 °C 1.8 V，100 MHz；活动来自布线后网表本身的逐周期重放（与 RTL 端口逐周期比对），
  寄生参数来自最终 SPEF。GPU 为核心 die（顶层 + 4 个象限 block），不含主机、外部 DRAM 与板级功耗；
  OpenRAM 宏的访问能量因其模型无有效表征而不计入（保留宏漏电与引脚电容，并报告逐宏访问次数）。
- CPU 与 GPU 的 P1/P2/P3 各自共享同一物理网表，但每个算子、每个 seed 的功耗各自由其负载活动计算。
- 协议用例（MINI-31/32/33）在各平台真实的握手接口上施加：GPU 为 `vortex_physical_top` 的存储请求/响应端口与
  主机命令响应；CPU 为 UART 结果流与 `asic_reset_i`（DFI 为固定时延接口，无握手）。具体映射见 `SPEC.json` 的
  `protocol_interfaces`。
- 不包含：软件安装包、Python 环境、容器镜像、编译缓存、中间 ODB、训练优化器状态。依赖通过
  `sources/third_party/sources.lock.json`、`sources/requirements-lock.txt`、`sources/requirements-bootstrap-lock.txt`
  与 `sources/sbom.spdx.json` 锁定；OpenROAD 补丁见 `sources/third_party/patches/`。

## 重跑

安装依赖后（`sources/scripts/install_and_run_p1_p4.sh`），各阶段入口脚本位于 `sources/scripts/`，
其输入/输出 SHA 绑定记录在各阶段证据中；所有重跑均在 2 vCPU / 8 GiB 限制下执行
（`sources/scripts/student_mini_resource_guard.py`）。
