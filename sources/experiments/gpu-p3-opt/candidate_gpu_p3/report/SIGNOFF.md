# GPU re-implementation and re-sign-off — sign-off

This is the isolated re-sign-off in `D:\student-mini-v1-gpu-resign`.  The
source package `D:\student-mini-v1-cpu-gpu` and the CPU build tree are read-only
inputs and were not modified.

## 2026-12-19 官方 latency-2 全芯片重新签核（最新）

本工作区按官方 latency-2 raw-boundary（`project-banked.v`）与权威 GPU fault wrapper
`integration/student-mini/gpu_fault_physical_top.sv` 完成最新物理实现与全芯片签核；以下只列实测证据。

### 物理实现与全芯片 10 ns STA

- top（wide config `top-config-wide`）：run `0bd83ac5a5f70e1306ddd7d01a3c11959801083c2fc5115b6f9e8c4e245a1905`，
  result `/mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-0bd83ac5a5f70e13`，
  `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`，DRC 0、antenna 0，4 macros / 16442 signal pins audit pass。
- q0：run `d451f828f1b9c90801d9722a53eb3855a4eda0e236433f8c33dda3e16661818f`，
  result `work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-final-c863e9f38d0713b6`，
  `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`，DRC 0、antenna 0，8 macros。
- q1：run `1917caf721293cfc049bed7f9ab9b0adfe22cda3521a6a4afd4cd2c63befd0fa`（`--resume-antenna`），
  result `work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-35f0066d46ff759a`，
  `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`，DRC 0、antenna 0，8 macros。最终物理库是在 pass8 路由上保留
  `buffer_r[35]` 时钟 skew cell，并对 `data_slice[5] ... macro_rdata[62]` 与 `net62318` 两条宏读数据
  路径添加 GCell 对齐的 met1–met4 直连 guide 走廊后 fresh DRT 重布；最终 `6_final.v` SHA-256
  `a7e0e25fc9f6dec4314247385373c9916955bdc8568a1e7f0deda0a33535a1e7`。修复前 pass8 路由因这两条 net
  的寄生电容退化（`0.0966→0.4195 pF`、`0.0253→0.3751 pF`）出现 19 条 setup 失败（worst `-2.687 ns`），
  未作为最终签核结果。
- q2：run `8a51a85eff141b9e290d8775ce2aba40466b16c6153a25b7c661b1725e071fe7`，
  result `work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-final-9e4cc74b5dbf4d0a`，
  `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`，DRC 0、antenna 0，17 macros。
- q3：run `3050f1ae9b32d77f8e353dc5dc5d0d299c11a7252f36f44cef8e9c7888993b33`，
  result `work/orfs/results/sky130hd/vortex_physical_top_q3/student-mini-gpu-block-final-267adda3ab6e476a`，
  `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`，DRC 0、antenna 0，4 macros。
- 全芯片 10 ns STA（`scripts/run_student_mini_gpu_fullchip_sta.py`，绑定上述 top + q0..q3 的最终
  `6_final.{v,spef,sdc}` 与 4 个 SRAM library）：
  - completion：`work/signoff/fullchip-sta/5df515c64b0922521c1e460eb874eed2afc8fb0d0f5a293365ed46294e651888/completion.json`，
    状态 **`GPU_FULLCHIP_SIGNOFF_PASS`**；
  - **setup WNS = +0.020 ns，TNS = 0.000 ns；hold WNS = +0.055 ns，TNS = 0.000 ns**（10 ns 时钟）；
  - 使用 `fullchip_fixed.sdc`（对虚拟 `io_clock` 追加 `set_clock_latency 4.5`）；报告
    `fullchip.rpt`，日志 `sta.log`；elapsed `412.94 s`，peak RSS `3,609,427,968 B`；
    24 个绑定输入 SHA-256 校验通过；
  - 最差 setup 路径：q2 icache tag_store macro `dout1[77]` → data_slice[5] macro `addr1[6]`，
    arrival 15.487 ns，required 15.507 ns（10.000 + 5.610 − 0.103），slack +0.020 ns；
  - 最差 hold 路径：q2 icache `fbuf_data_r[60]` → data_slice[1] macro `din0[28]`，
    arrival 6.346 ns，required 6.290 ns（6.346 − 0.056），slack +0.055 ns。

### Gate-level replay 与功耗（官方 latency-2 final views）

- 重放引擎：在保持参考 `gatesim` 引擎零延迟事件语义、逐周期输出比较、race 计数、macro 模型与访问计数完全一致的前提下，编译了紧凑重放引擎 `gatesim_fast2`（完整 latency-2 replay 使用，SHA-256 `b50d91e17ae3f8b195727ed9c7f44443f98afaf39d9fb929c65d4d8a4092951f`，源码副本 `work/optimization/official_latency2_evidence/gate/gatesim_fast2.cpp`）：
  加载时把 `355,437 / 658,708` 个 unary identity/inverter 门折叠为每 net 的 source+parity alias，并把纯时钟树折叠为 `clk_i` 极性（每个时钟沿只触发预计算的低/高沿 flop 与 macro clock 事件）；原程序 `nets=767157, elements=658708, flops=105416, macros=37` 压缩为 `nets=411720, elements=303271, flops=105416, macros=37`，net value 位打包、fanout metadata 内联前两级 fanout/ffan，最后两级用 20/17-bit sentinel 与 overflow 列表；不产生 SAIF/toggle 计数。
- Nano RTL 调度根因修正：Nano gate replay 首轮在 q00..q11 于 cycle 66117–67054 出现相同数据位段 mismatch（首错 q00 cycle 66435 bits 924..1243，均为同地址 cache line writeback 数据的低 320 bit）。根因是 OpenRAM behavioral model 的 Verilator 调度语义：同一 macro 同一时钟沿对同一地址同时发生 read/write 时，read 端口在 active 区域先捕获写前（old）memory 值，而最初的紧凑/参考引擎 `process_edge()` 先执行 write 再执行 read，读到了 new 值。仅在 `process_edge()` 中把 macro read 事件调整到 write 事件之前（`gatesim_fast3`，SHA-256 `fdb31cb6b50d927e12b8a71e26cdddadbcbdac1b8275be3c6dfe0c8108b8c167`，源码副本 `work/optimization/official_latency2_evidence/gate/gatesim_fast.cpp`），其余门级/宏模型/检查逻辑不变；q00 prefix 66k/200k 与全部 12 题完整 replay 均转 exact。
- 引擎等价性交叉验证：对参考引擎已完成并保存 `gatesim.json` 的全部 `33/33` 个 canonical 官方 latency-2 样本重放（30 candidate + 3 baseline，合计 `3451768` cycles）分别用 `gatesim_fast2` 与 `gatesim_fast3` 重跑并逐字段比较：`cycles`、`checked_cycles`、`mismatched_cycles`（全 0）、`races`（全 0）、`macro_read_write_conflicts`、`windows`、`macro_reads`、`macro_writes` 全部一致，`failures=0`。汇总：`work/optimization/official_latency2_evidence/gate/replay_engine_validation.json` 与 `replay_engine_nano_validation.json`。
- 完整 `1000×2` gate-level replay（官方 latency-2 final views，2026-12-19 实测完成，引擎 `gatesim_fast2`）：
  - baseline **1000/1000** + candidate **1000/1000** 共 **2000/2000** 全部精确；`mismatched_cycles=0`、`races=0`；
  - 累计 cycles `284412526`（baseline `167784943` + candidate `116627583`），累计 checked cycles `284396526`；candidate checked cycles 范围 `27976–306996`，baseline checked cycles 范围 `28134–365114`；
  - 2000 条源 trace 的 `record.json` 全部 `complete=true, exit_code=0`，输出 bits 与 golden `1000×2` 逐条一致（`outputs_match_golden_count=2000/2000`）；六个 `[0:1]→[1:0]` memory 握手端口交换与“无端口删除”检查 `2000/2000`；源 trace SHA-256 校验 `2000/2000`（读取 `2110273917` byte）；
  - 每个 trace 的 `replay_record.json` 记录 original/adapted trace SHA、端口交换列表、engine SHA、原始/压缩计数与窗口统计；汇总：`work/optimization/official_latency2_evidence/gate/replay_full_summary.json` 与 `replay_full_verified_summary.json`。
- 完整 gate-level Nano `12/12` 题 replay（2026-12-19 实测完成，引擎 `gatesim_fast3`，修正 macro read-before-write 调度）：
  - q00..q11 全部精确：`mismatched_cycles=0`、`races=0`，累计 cycles `95290216`，累计 checked cycles `95290120`；
  - 12 条 candidate Nano RTL 端口 trace 逐周期全部输出 exact（含 host/memory 输出）；RTL 日志 `STUDENT_NATIVE_GPU_COMPLETE` 12/12；RTL 日志 token 与 `nano_rtl_summary.json` 期望 token 12/12 完全一致；
  - token 序列：q00: [23, 52, 109, 4]; q01: [23, 52, 109, 4]; q02: [23, 52, 109, 4]; q03: [67, 73, 58, 30, 68, 8, 4]；q04: [67, 73, 58, 30, 68, 8, 4]; q05: [67, 73, 58, 30, 68, 8, 4]; q06: [67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]；q07: [67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]; q08: [67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]; q09: [92, 16, 15, 8, 4]；q10: [92, 16, 15, 8, 4]; q11: [92, 16, 15, 8, 4]；
  - 汇总：`work/optimization/official_latency2_evidence/nano/nano_full_summary.json` 与 `nano_verified_summary.json`。
- 功耗（官方 latency-2 final views，OpenROAD `report_power` + exact gatesim SAIF；不估测缺失活动）：
  - q0..q3 block power（30 candidate workloads，block final ODB/SDC/SPEF + 从 exact replay 提取的 block SAIF；OpenRAM `internal_power` 剔除，保留 macro leakage 与引脚电容）：平均 block power **1004.229098 mW**，总 block energy **30.611542 mJ**；30×4 blocks 共 1,471,680 个未注释 pin 全部是物理 only `ANTENNA_*` diode，非天线未注释 pin 为 0（含二极管 pin annotation `96.345%`–97.713%）。汇总：`work/optimization/official_latency2_evidence/power/power30_cand_summary.json`。
  - top-level/glue power（同一 30 candidate workloads 的 canonical `window.saif` 在 `vortex_physical_top` 全层次 scope；top final ODB/SDC/SPEF，top view 含 1139 个顶层 buffer/inverter、4 个 block macro instance 与 fill/tap/diode physical cells；4 个 block abstract liberty 均无 `internal_power`/`leakage_power` group，故不重复计入 block 内部功耗）：平均 **1.208588 mW**（总 top energy **0.036841 mJ**），占 full-chip 平均功耗 **0.1202%**；每个 workload 未注释 pin 为 `91` 个物理 `ANTENNA_*` diode，非天线未注释 pin 为 0（含二极管 pin annotation 最小 `99.5703%`）；跨 `33` 个 top 视图 workload 共 `3003` 个未注释 pin 全部为 `ANTENNA_*` diode（非天线 `0`）。汇总：`work/optimization/official_latency2_evidence/power/power_top_summary.json` 与 `power_top_records.json`。
  - full-chip total（层次划分：q0..q3 block 内部功耗 + top-level/glue+顶层互连+block pin 电容功耗；block 内部不在 top ODB，block abstract liberty 无内部/漏电功耗 group 避免重复计数）：
    - 30 candidate workloads 平均 **1005.437686 mW**，总 energy **30.648382 mJ**（其中 blocks `1004.229098 mW` / `30.611542 mJ`，top/glue `1.208588 mW` / `0.036841 mJ`）；
    - 3 个 seed-01 workload 配对（ordinals `0/330/660`）：base full-chip 平均 **1005.130883 mW**、总 energy **4.053486 mJ**；candidate 平均 **1005.426726 mW**、总 energy **3.060451 mJ**；平均 power `+0.029%`（range `-0.019% .. +0.126%`），总 energy `-24.498%`（equal-weight mean `-17.184%`，range `-48.189% .. -1.613%`）；
    - 汇总：`work/optimization/official_latency2_evidence/power/power_fullchip_summary.json`（含 `power_paired3_record` 已有的 block-level paired3 对照）。

### 未完成项与披露

- 无未完成项：官方 latency-2 视图的 full `1000×2` gate-level replay、full `12/12` Nano gate-level replay、top-level/glue 与 full-chip total power 均已实测完成；先前 HOLD 全部关闭。
- 披露：完整 `1000×2` latency-2 重放使用经 `33/33` 参考引擎样本逐字段验证的紧凑引擎 `gatesim_fast2`（SHA-256 `b50d91e17ae3f8b195727ed9c7f44443f98afaf39d9fb929c65d4d8a4092951f`）；Nano 重放使用修正同沿 macro read/write 冲突顺序（read-before-write，与 Verilator OpenRAM 模型一致）的 `gatesim_fast3`（SHA-256 `fdb31cb6b50d927e12b8a71e26cdddadbcbdac1b8275be3c6dfe0c8108b8c167`，同样经 `33/33` 参考引擎样本逐字段验证）。两个引擎均省略 SAIF/toggle 计数；`gatesim_fast3` 的调度修正仅影响同 macro 同地址同沿冲突的 read 返回值，官方 latency-2 样本/完整输出不受影响，而 Nano 完整 trace 需要该修正。power 仅对 30 candidate workloads 与 3 个 seed-01 配对 workload 测量（block + top-level/glue 层次划分），不覆盖 1000 条 workload 的功耗；OpenRAM SRAM `internal_power` 因库模型无效被剔除，仅保留 macro leakage 与引脚电容。所有证据副本位于 `work/optimization/official_latency2_evidence/`；`work/optimization/evidence.json` 与 `work/optimization/gate_power_evidence.json` 已写入更新后的 `official_latency2_resignoff`。

## 当前 GPU 交付结论（签核摘要）

| 项目 | 状态 | 关键证据 |
|---|---|---|
| 物理实现 top + q0..q3 | PASS：全部 `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`，DRC 0、antenna 0 | `work/runs/<run-id>/completion.json`，`official_latency2_evidence/completions/` |
| 全芯片 10 ns STA | PASS：setup WNS **+0.020 ns**/TNS 0，hold WNS **+0.055 ns**/TNS 0 | `official_latency2_evidence/completions/fullchip_sta.json`、`fullchip_sta/fullchip.rpt` |
| Post-route gate replay 1000×2 | PASS：baseline 1000/1000 + candidate 1000/1000，2000/2000 exact，0 mismatches/0 races | `official_latency2_evidence/gate/replay_full_verified_summary.json` |
| Gate-level Nano 12/12 | PASS：12/12 exact，0 mismatches/0 races，tokens 与 RTL summary 12/12 一致 | `official_latency2_evidence/nano/nano_verified_summary.json` |
| Full-chip 功耗/能耗 | PASS：30 candidate 平均 **1005.437686 mW**、总 energy **30.648382 mJ**；配对3 power +0.029%、total energy −24.498%、mean −17.184% | `official_latency2_evidence/power/power_fullchip_summary.json` |
| RTL board 1000 条 | PASS：baseline/candidate 均 1000/1000 exact；整体 geo cycle +25.74%，P3 +86.27% | `work/optimization/summary_full/summary.json` |
| Protocol MINI-31/32/33 四处 90 条 | PASS：baseline RTL / candidate RTL / baseline routed / candidate routed 各 90/90；routed 为真实协议桥 trace 在官方 latency-2 routed program 上逐周期 exact replay（0 mismatches/0 races） | `report/measurements/a24_gpu_protocol_qualification.json`、`report/logs/gpu_protocol_a24/` |
| Nano SimX / RTL 12 题 | PASS：均 12/12 exact；RTL geo cycle +39.68%，SimX +39.48% | `work/optimization/nano_rtl_summary.json`、`nano_simx_summary.json` |
| ???? GPU RTL ?? | **A3.5 PASS?A3.2 = 0/1**?????????5????????????????????? tokens/??/??/?????? exact post-route gate replay?0 mismatched/0 races??????5??????????????????????? A3.2 ????? 0/1 | `work/optimization/nano_open_questions/root5/record.json`?`tomorrow_weather/record.json`?`open_question_gate_summary.json` |
| 复现与证据一致性 | PASS：`scripts/reproduce_gpu_optimization.sh verify` / `official` 与 `scripts/verify_gpu_deliverables.py` | `GPU_REPORT.md` §1.3 |

## 工具链与环境

- WSL Ubuntu；OpenROAD 26Q2（`/home/qunqing/openroad-deb/usr/bin/openroad`）、OpenSTA 3.1.0、
  Yosys 0.71；锁定 ORFS `/home/qunqing/orfs-aabf2a/flow`（commit `aabf2a39`）；
  锁定 OpenRAM `/home/qunqing/openram-locked` + `/home/qunqing/OpenRAM`；PDK_ROOT 指向 CIEL sky130A。
- 环境入口 `scripts/env.sh`；重建后的 Vortex 3.0 / v3.0.1 工具链位于
  `/mnt/d/open-soc-ai-labs-vortex-tools` 与 `third_party/`（Verilator 5.046、riscv32-unknown-elf-gcc 12.2.0、
  LLVM/clang 20.1.8、chipStar、POCL、Mesa、sv2v v0.0.13、libc32/libcrt32）；
  预构建分包由 `scripts/verify_parts.sh` / `scripts/assemble_toolchain.sh` 校验重组。
- 复现与 clean-room 入口：`scripts/cleanroom_bootstrap.sh`（`check|bootstrap|all`，固定 ORFS
  `aabf2a397059704f68ddafe7e2c8bd1a0e7c65f5`、OpenROAD `26Q2-1164-g08f67ee5ec`（deb SHA-256
  `f3f1eeaa...`）、OpenSTA 3.1.0、Yosys `0.71+185`/oss-cad-suite `20261202`、OpenRAM
  `b2b069ce119d1488cbe6883b2240bceb5c7ce29a`、sky130A CIEL `120b0bd69c745825a0b8b76f364043a1cd08bb6a`、
  Vortex v3.0 源与 release-v3.0.1 分包 `203a9ec5...` SHA-1 校验，缺失时自动从固定 URL 下载）与
  `scripts/reproduce_gpu_optimization.sh`（`verify|full|official|env`）；详见 `GPU_REPORT.md` §1.3。
- 新格式受控实验：`scripts/run_format_experiment.py` 在派生输入上只改 scale 字段，验证
  q22 scale 非 2 的幂时 `q22_only` 收益消失（1.0007x）、最终候选降至 1.3627x，而 gate/up
  非 2 的幂与 P1/P2 非 2 的幂 scale 仍保持 fast scale 收益；28 次运行全部与 baseline 逐位一致
  （`work/optimization/format_experiment/results.json`）。
- 当前官方 q2 视图手算与迁移验证：`scripts/gpu_handcalc_q2.py`（24 级逻辑努力）、
  `scripts/gpu_elmore_q2.py`（`net43212`，+0.30%）、`scripts/analyze_format_config_transfer.py`、
  `scripts/analyze_c2_bottleneck.py`；证据和表格见 `GPU_REPORT.md` §3.1/§3.2/§4.8。

## 历史记录（已被官方 latency-2 结果取代）

2026-12-12 至 2026-12-15 的早期 latency-3 / 旧 ECO 视图结果、旧 top 端口 buffer 缺陷诊断及当时
未关闭的 HOLD 记录已归档到 `SIGNOFF_HISTORY.md` 与 `STATUS_HISTORY.md`，仅用于保留原始过程与日志可追溯性，
不作为当前结论；原始日志和记录仍保留在 `work/` 各子目录中。
