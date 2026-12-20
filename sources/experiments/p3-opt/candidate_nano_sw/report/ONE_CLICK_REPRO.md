# CPU 候选一键复现（A4.1）

本页给出一条从“安装最小工具”到“得到 CPU 结果”的可执行流程，适用于干净 Ubuntu 24.04 容器或已启用的 WSL/Linux。所需最小包：`python3 gcc libc6-dev libstdc++6 ca-certificates`（`libc6-dev` 提供 C1 host 实验编译所需的 libc 头文件）。

## 默认一键入口（A4.1）：自动执行完整 CPU + GPU 链

根目录 `bash reproduce_latest.sh` 默认 `GPU_FULL_CHAIN=auto`：检测到 canonical 完整 workspace（`/mnt/d/student-mini-v1-gpu-resign` 或 `GPU_WORKSPACE`）或离线 workspace bundle（`--bundle`/`GPU_FINAL_VIEW_BUNDLE`）时，自动执行 CPU 一键复现、cleanroom check 与 `reproduce_gpu_optimization.sh official` 完整链（全芯片 STA、final-view gate compile、1000×2 gate replay、Nano 12/12、30+3 SAIF power），随后执行 staged 校验；只有完整 workspace/final views 缺失时才退回 staged 校验并明确打印原因。强制仅 staged 校验设 `GPU_FULL_CHAIN=0` 或传 `--staged`；强制完整链传 `--full`。默认一次实跑完整日志：`logs/reproduce_latest_default_full_20261220.log`（`ALL LATEST CPU+GPU CHECKS PASSED`，`EXIT=0`）。

## 方式 A：Docker 一次构建并运行

仓库根目录已提供 `Dockerfile`（`FROM ubuntu:24.04`，安装 `python3 gcc libc6-dev libstdc++6 ca-certificates`，然后自动运行一键脚本）：

```bash
docker build -t cpu-candidate-repro .
docker run --rm cpu-candidate-repro
```

预期最后一行：`ALL LATEST CPU+GPU CHECKS PASSED (reproduce_latest.sh).`（CPU 阶段末行另有 `ALL CHECKS PASSED (one-click CPU reproduction).`）。需要完整 EDA 链时使用 `--full-check`（快速环境/工具/视图检查）或 `--full`（执行完整 official 链）。GPU 完整 EDA official 链（需原始 workspace/final views 与 ORFS/OpenROAD/Vortex）现为显式一键模式：在具备 full workspace 的机器上运行 `bash reproduce_latest.sh --full-check`（跑 CPU+GPU staged 校验 + cleanroom 工具/输入/final views 环境检查）或 `bash reproduce_latest.sh --full`（再自动执行 cleanroom check/bootstrap 与 `reproduce_gpu_optimization.sh official` 全链路）；或 `GPU_WORKSPACE=<path> bash sources/experiments/gpu-p3-opt/candidate_gpu_p3/one_click_reproduce_gpu.sh --full`，见 `GPU_REPORT.md` §1.3。已实际执行 `bash reproduce_latest.sh --full` 完整链（CPU 复现 + cleanroom 环境检查 PASS + GPU official 1/9–9/9 + 83/83 项校验，末行 `ALL LATEST CPU+GPU CHECKS PASSED`、`EXIT=0`），完整日志存于 `logs/reproduce_latest_full_20261220.log`。

## GPU 离线 workspace bundle 已随包交付（A4.1 修复）

- 打包文件：`sources/experiments/gpu-p3-opt/candidate_gpu_p3/evidence/offline_bundle/parts/` 下 9 个 <100MB 分片（`gpu_offline_bundle.py ensure`/`one_click_reproduce_gpu.sh` 自动重组成 `gpu_official_latency2_workspace_bundle.tar.gz`），759,102,796 bytes，SHA-256 `a8b8524c9cf77b871b92f26eed337e1f94126be8f77dbf1c652ed1673d6d2166`；manifest `workspace_bundle_manifest.json` 逐文件绑定。
- `bash reproduce_latest.sh --full` / `one_click_reproduce_gpu.sh --full` 自动检测该 in-tree bundle，若 canonical `/mnt/d/student-mini-v1-gpu-resign` 不存在则先 `verify`（大小/SHA/成员）再 `hydrate`，随后 `cleanroom_bootstrap.sh check`；若缺失 pinned 工具则自动执行 `bootstrap --install-system`（可用 `GPU_BOOTSTRAP=0` 禁止），然后跑完整 official latency-2 链。
- 根 `Dockerfile` 默认 `GPU_FULL_CHAIN=0`（最小工具 CPU 重放 + GPU staged 校验 + in-tree bundle 哈希校验，离线可跑）；需要容器内跑完整 EDA 链时 `docker build --build-arg GPU_FULL_CHAIN=auto`（按 `GPU_REPORT.md` §1.3 提供工具/网络）。pinned OpenROAD/OpenSTA deb 已随包提供于 `vendor/openroad_26Q2-1164-g08f67ee5ec_amd64.deb`（63,800,256 bytes，SHA-256 `f3f1eeaa...168a3`），`one_click_reproduce_gpu.sh --full` 会自动导出 `OPENROAD_DEB`，在 apt 干净机上自动安装其运行库依赖，不再要求手工提供 `OPENROAD_DEB_URL`。
- 实测/校验日志：`GPU/evidence/logs/offline_bundle_verify_20261220.log`（已放入；本机 `gpu_offline_bundle.py verify` 对 in-tree archive 返回 PASS）。

## CPU 25 bank/top 物理重建一键入口（A4.1 修复）

- 入口：`bash sources/experiments/p3-opt/candidate_nano_sw/report/scripts/rebuild_candidate_nano_sw_physical.sh check|bootstrap|rebuild|all`。
- 输入（随包）：`report/scripts/cpu_physical_rebuild/inputs/`：25 个 v2 registered ROM bank 行为源、top `top_final.v`/`macro-blackbox.v`/`macro-placement.tcl`、bank 约束/SDC、KLayout tech、GDS audit 脚本；脚本包含 bank ORFS flow、25-bank functional sweep、top flow、8 轮 antenna repair、finish、GDS merge、物理指标收集。
- 依赖：OpenROAD 26Q2、Yosys 0.71+185、ORFS aabf2a39、OpenRAM locked、sky130A PDK、KLayout 和 OpenRAM `vortex_sp_32x1024_w4` 宏视图（均可通过环境变量覆盖：`ORFS_FLOW/OPENROAD/YOSYS/ORFS_DIR/OPENRAM_DIR/CIEL_PDK/ORAM_MACRO_DIR/CPU_PHYS_WORK`）；`bootstrap` 会 apt 安装基础包、clone/checkout pinned ORFS/OpenRAM，缺失的 OpenROAD/Yosys/PDK 给出 GPU cleanroom bootstrap 自动安装入口。`check` 已验证输入/环境/现有 v2final 物理与 A2/D5 证据全部 PASS。

## 方式 B：Linux / WSL 直接运行

```bash
bash sources/experiments/p3-opt/candidate_nano_sw/report/one_click_reproduce_cpu.sh
# 可选：再复现 A3 √5 开放问题 RTL 日志
bash sources/experiments/p3-opt/candidate_nano_sw/report/one_click_reproduce_cpu.sh --with-sqrt5
```

脚本在工具缺失时会自动执行 `apt-get update && apt-get install -y python3 gcc libc6-dev libstdc++6 ca-certificates`（需 root 或 sudo）；也可用 `CC=... PYTHON=... SKIP_INSTALL=1` 指定既有工具。完整运行约 2~4 分钟。本仓库中的一次实测记录见 `logs/one_click_repro.log`（2026-12-20 在全新 HOME + 最小环境下重跑 `--with-sqrt5`，`44/44 checks passed`，最终输出 `ALL CHECKS PASSED`）；根 `reproduce_latest.sh` 完整串联实跑日志见 `logs/reproduce_latest_20261219.log`（CPU 重放 byte-identical + GPU staged 83/83，`ALL LATEST CPU+GPU CHECKS PASSED`，`EXIT=0`），单独 CPU 复跑日志见 `logs/cpu_one_click_rerun_20261219.log`（`EXIT=0`）；根 `reproduce_latest.sh --full` 完整 GPU official 链实跑日志见 `logs/reproduce_latest_full_20261220.log`（`EXIT=0`）。

**干净环境完整链复跑（2026-12-20，item 4）**：将工作区（排除 `.git`）复制为全新快照，设置全新空 `HOME`/`TMPDIR` 且用 `env -i` 最小环境变量，执行 `bash reproduce_latest.sh --full`，一次完成 CPU 一键复现（`44/44 checks passed`）→ GPU staged 校验（`files_checked=11364 PASS`）→ `cleanroom_bootstrap.sh check`（环境/工具/输入/final views PASS）→ GPU official latency-2 1/9–9/9（STA、gate program、1000×2 replay、Nano 12/12、30+3 power）→ 83/83 校验，最后 `ALL LATEST CPU+GPU CHECKS PASSED (reproduce_latest.sh).`，包装脚本记录 `EXIT=0`。原始日志 `logs/reproduce_latest_cleanroom_full_20261220.log`（1,187,465 bytes，SHA-256 `759d26d9...488c7`），环境与结果元数据 `logs/reproduce_latest_cleanroom_full_20261220.meta.txt`。说明：本次为干净仓库快照 + 全新 HOME/最小环境；基础工具与 pinned EDA 工具已位于文档路径并由 `cleanroom_bootstrap.sh check` 核验，未在本次重新下载安装（空机从网络安装仍需按 `GPU_REPORT.md` §1.3 提供 `OPENROAD_DEB_URL`/网络）。

## 一次运行完成的 5 步

1. **校验打包证据**：根 `verify_release.py`（baseline 包完整性，`problem_count=0`）+ `verify_all.py` + `verify_candidate_numbers.py`（候选全部 44 项检查，实际输出 `44/44 checks passed`）。
2. **重新编译并运行 C.1 host 实验**：`report/measurements/c1_experiments/run_c1_experiment.py` 用本地 gcc 从冻结 `vpath` 源码重新编译 baseline + 格式变体，重跑 1000 条输入；验证 BF16 截断 543/3248、BF16 half-up 196/592、5 条 tie 单元测试命中。
3. **校验固定运行时资产**：`report/repro_assets/ASSETS.json` 绑定 `vcpu_boundary_replay`（SHA `3d2cba9f...`）、v2 `sim_rom.init`（SHA `937f6ca0...`）、q06 SDRAM init 包（gzip tar）与 sqrt5 bank3 覆盖文件。
4. **重放 v2final CPU RTL q06 weather**：用固定 RTL 边界回放二进制 + v2 sim_rom + q06 内存输入，在临时目录重跑 1000 records + 11 weather tokens；输出与打包的 `nano12/q06-console.log` **逐字节一致**（SHA `0a328b14...`），即重现已发布 A2/D.1/D.4/Nano 的 RTL 结果。
5. **可选重放 A3 √5**（`--with-sqrt5`）：用打包的 sqrt5 bank3 覆盖输入重跑开放问题 RTL，输出与 `report/logs/open_q_sqrt5_v2_rtl_console.log` **逐字节一致**（SHA `7a66fbbb...`，仍是天气模板 tokens，A3.2 仍 0/1）。

脚本只在临时目录写运行产物，不修改仓库内任何打包证据；可通过 `ONECLICK_KEEP=1` 保留临时目录。

## 边界说明

- 一键流程覆盖 **CPU 候选的可评分结果**：打包证据校验、C.1 host 数值格式实验、v2 RTL 1000 records + Nano 会话、A3 √5 日志重放；`reproduce_candidate_nano_sw.sh rebuild-physical` 调用 `rebuild_candidate_nano_sw_physical.sh` 一键入口从源码重建 25 bank/top 物理（依赖 pinned ORFS/OpenROAD/OpenRAM/PDK/KLayout，`bootstrap` 自动安装基础包并在缺失时提示自动安装入口）。
- CPU √5 开放问题布线后门级 replay 入口：`bash report/scripts/run_open_q_sqrt5_routed.sh`（`--prepare-only`/`--smoke`/`--finalize-only`，打包 v2final routed harness 与 sqrt5 SDRAM 输入准备+校验脚本；完整约 150M 周期单核需数小时，完成后写 `measurements/a3_sqrt5_open_question_routed.json`）。
- 复现运行时使用 `report/repro_assets/` 中 SHA 固定的 v2 RTL 回放二进制与 `sim_rom`，因此不要求接收方各自安装 Verilator/LiteX/RISC-V GCC/OpenROAD 才能得到 CPU 结果；这些资产 SHA 已写入 `ASSETS.json` 与 `evidence_index.json`。
