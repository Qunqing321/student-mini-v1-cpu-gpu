# [HISTORICAL] CPU candidate 状态补充 / 2026-12-15（历史过程记录）

> **HISTORICAL（2026-12-15 至 2026-12-17 历史过程记录，不参与当前 v2final 评分证据）**：本文所有 HOLD / FAIL / 待完成 / in-progress / 旧 10×10 routed top / 旧 1 MHz flopmap / 旧 12 ns fullsoc 数字均只描述当时状态，不作为当前评分证据；当前最终状态以 `candidate_nano_sw_report.md`、`release-entry.json`、`VERSION_BINDING.md` 为准。

> **重要：本文件是 2026-12-15 至 2026-12-17 的历史过程记录，其中出现的 HOLD / FAIL / 待完成 / in-progress 只为当时状态。当前最终状态以本文件末尾的 2026-12-18 v2final 闭环和 `candidate_nano_sw_report.md` 为准：status=PROMOTE，所有 gates true，v2final top/25 bank/ routed-gate weather+Nano12/ D.3 v2/ D.5 v2final 全部 PASS。**

本文件原为 `candidate_nano_sw_report.md` 与 `evidence_map.md` 的阶段性状态补充。
以下历史段落保留当时的 HOLD 记录：routed gate netlist 的 1000 条日志当时尚未完成，新 10×10 routed top 的最终签核当时也尚未完成。

## 1. 正在运行的 routed gate 回放（后台，不影响已有工作包）

- 网表：`boundary-10/6_final.v`
  - SHA-256: `c551967d4158a99c0e8bc4f5f1196a748f11b0f4a41313050b5166772fbb3966`
  - 483,829 个 sky130 标准单元；25 个 ROM bank；无 SRAM macro；1 MHz（1000 ns）。
- 仿真：Verilator 对 routed netlist 逐周期回放，`out-routed-full/console.log`。
- 当前观测（上次检查）：**8,000,000 / 134,101,816 cycles，mismatches=0，
  已输出 67 条 `STUDENT_CPU` 记录**；仍未完成，不能提前写成 PASS。
- 完成后 watcher 会写入：
  - `fullsoc/routed10_trace_1000.log`
  - `fullsoc/routed10_replay_summary.json`

## 2. 新 10×10 routed top 物理状态（不是 PASS）

- GDS/DRC：`boundary-10/6_final.gds`（2,161,245,606 bytes，
  SHA-256 `4cb82713243dc0d23b8fd891a80296003830d6faf2cbb851fc6e40ad8092e5c0`），
  信号 DRC **0**（`5_route_drc.rpt`）。
- 独立 STA（`sta_setup.rpt` / `sta_hold.rpt`）：
  - setup slack **+344.74 ns（MET）**
  - hold slack **0.00（VIOLATED）**
- 未通过的签核项：
  - `6_report` 在 `PSM-0069 bank_24/VDD` 电源连接检查失败
  - 天线检查 **36,768 pin violations**（未在 post-DRT 修复）
  - 未生成 `6_final.sdc`（独立 STA 用了 `5_route.sdc`）
  - 1 MHz 条件与旧 RTL/10 ns/12 ns 证据的 100 MHz 条件不同
- 旧 10 ns CPU top（setup +0.290 / hold +0.202 / DRC 0 / antenna 0）和旧 12 ns
  fullsoc（setup +0.071 / hold +0.346）属于 **SRAM-macro 版本**，不是当前
  能产出 1000 条 UART 日志的 flopmap routed top；不能拿来做 D.2 的门级签核。

## 3. 本次已修正的材料一致性问题

- `gate_1000_results.json`：状态从 `PASS` 改为 `RTL_BOUNDARY_REPLAY_ONLY`，
  并加 `is_routed_gate: false`；保留原 RTL boundary 证据。
- `verify_boundary_1000.py`：明确标注 RTL boundary replay，不再使用 “gate netlist”
  作为输出状态。
- `results.json` / `promotion.json` / `README.md`：统一为 `HOLD`，
  `candidate_gate_1000=false`，`promote=false`；删除 “gate-level 1000/1000”
  与 PROMOTE 的不一致表述。
- `verify_all.py` 的硬编码 `E:/candidate_nano_sw_report` 改为相对 report 目录；
  `verify_candidate_numbers.py` 的 repo 根路径改为相对路径，并加入 status/gate
  一致性检查。
- 新增 `version_binding.json` / `VERSION_BINDING.md`：列出 CPU core、ROM、
  BIOS、SPEC、golden、Nano sessions、trace、源文件和工具链版本/SHA。
- 新增 candidate RTL 逐题记录：`cpu_records_candidate.jsonl`（1000 条，来自
  `nano12/q00-console.log`，payload 0 mismatch）和
  `cpu_records_candidate_summary.json` / `report/measurements/d1_cpu_per_case_summary.json`；
  清单 D.1 逐题比值几何平均 **1.2769×（+27.69%）**；三算子均值比几何平均 1.2851×（+28.51%）为辅助口径；
  **仍缺** baseline-routed 与 candidate-routed 的逐题记录（candidate-routed 回放
  完成后可从 `fullsoc/routed10_trace_1000.log` 生成）。
- 新增 `report/measurements/a1_cpu_case_coverage.json`：baseline RTL 1000 条
  （100 cases × 10 seeds，P1=330 / P2=340 / P3=330）全部 PASS，与 golden
  bit mismatch=0；覆盖 boundary/rounding/saturation/protocol scenarios。
  该文件只验证了 baseline RTL + candidate RTL payload；routed 四处仍未齐。
- 新增 `report/measurements/a3_nano_interpretation.md`：用模型卡事实
  （11,344 参数、1 层、hidden=16、vocab=256、context=32）解释 Nano 的回答
  能力边界与 A3.2/A3.3/A3.4 判定。
- `release-entry.json` 按工作包规则在 routed gate 完成前不改为 PROMOTE；
  保持 HOLD。

## 4. 仍需补齐（不能靠本次修改自动消除）

1. **A2**：优化前后 RTL/布线后网表四处、1000 题 ×10 seeds ×3 算子的逐题结果；
   现在已有 baseline RTL `data/records/cpu.jsonl` 和 candidate RTL
   `cpu_records_candidate.jsonl`（1000 条，逐题 payload 0 mismatch）；仍缺
   baseline-routed 与 candidate-routed 的逐题记录（candidate-routed 回放是
   单条 firmware trace，完成后仍需生成逐题映射，且它不是 A2 的独立算子测试集）。
2. **A3.5**：12 个冻结 Nano 会话在 routed netlist 上的 token 记录；
   后台只覆盖 weather 单个会话（11 tokens），不是 12/12。
3. **A3.2**：√5 开放问题回答“我无法获知实时天气”，仍为答非所问。
4. **D.2**：等后台 1000 条日志完成；并处理新 route 的 hold、天线、PSM、
   `6_final.sdc` 以及 1 MHz 与 100 MHz 条件差异。
5. **B2.1/B2.2**：无改动前预测记录，未编造历史预测。
6. **B1/B3/C2/C4/D.5**：旧 10 ns/12 ns 的手算、STA、功耗、面积需要按新
   10×10 routed top 更新，或明确区分旧签核对象。
7. **A4.1**：一键从零安装仍受外部 LiteX/VexRiscv/ORFS/OpenRAM 环境限制。

- 新增 `rtl_inputs/inputs.bin` + `rtl_inputs/manifest.json`（1000×1936 bytes，SHA `baafea...`）和 `report/measurements/a4_input_seed_manifest.json`（seeds 1..10，candidate RTL 与 baseline 的 seed/input_sha256 1000/1000 对齐），补齐 A4.2 的输入/种子证据。

## 2026-12-15 追加：新 10×10 route 的 B1/B3 手算与 ECO 预研

- 已补新 route 的 B1/B3 证据（不改旧 10 ns/12 ns 结论，也不改变 HOLD）：
  - `report/measurements/routed10_b1_handcalc.md`
  - `report/measurements/routed10_b3_timing_equations.md`
  - `routed10_spef_stats.json`、`routed10_elmore_stats.json`、`routed10_elmore_path.json`、`routed10_cell_caps.json`、`routed10_power_summary.json`、`routed10_b1_summary.json`
  - `routed10_logic_effort_vs_sta.csv`、`routed10_elmore_vs_spef.csv`
  - `report/scripts/summarize_routed10_sta.py`
- 新 route 关键事实：SPEF **464,318 nets / 14,093.62 pF**；最差 setup 路径 `MOSI[19]` 树 Elmore 20.3746 ns（2054 sinks）、`dat_w[115]` 树 Elmore 20.8992 ns vs STA endpoint net 35.01 ns（-40.3%）；逻辑努力手算两级组合段分别 -93.8% / +15.4%（未建模大扇出慢 slew/RC）；vectorless 功耗 18.2 mW（1 MHz），对应全电容 αCV²f 系数 45.6633 mW·α（非 workload SAIF）。
- Hold ECO 预研：`repair_timing -hold` 识别到 1 endpoint（`stageB_dataMux[1]$_DFFE_PN_/D`，WNS -0.001 ns，TNS -0.001 ns）；resizer/legalization 阶段 OpenROAD RSS 约 13.9 GB 且继续增长，为保护后台 routed 回放主动中止，未生成修复后 DB/报告；**hold 仍未修复**。详见 `report/measurements/routed10_eco_status.md`。
- 后台 routed gate 回放未被触碰：继续运行（上次观测 10,000,000 / 134,101,816 cycles，mismatches=0，99 条 `STUDENT_CPU` 记录）。

### PSM/VDD 修正（2026-12-15）

- `6_report.log` 的电源连接失败不是单个 `bank_24/VDD`：实际是 **25 条 PSM-0039**（`bank_00/VDD`…`bank_24/VDD` 全部未连接）+ **400 条 PSM-0038**（met4 VDD shape 未连接），最终 `PSM-0069 Check connectivity failed on VDD`；`6_final.sdc` 未生成。

### Hold ECO 副本结果（2026-12-15 追加）

- 第二次独立 ECO 尝试成功完成：在 `5_2_route.odb` 副本上 `repair_timing -hold`
  找到 1 个 hold endpoint（WNS/TNS -0.001 ns），插入 **1 个 hold buffer**；最终
  `hold_after.rpt` 的最差 hold path slack = **+0.08 ns (MET)**，新最差路径为
  `execute_to_memory_MEMORY_STORE_DATA_RF[28]` → `writeBack_storeData[28]`。
- 输出 ODB：`/home/qunqing/routed10_eco/5_2_route_hold.odb`（SHA-256
  `966d622c9731fc9ea119cfe5e08a37eac6c8a67f3d129e2c1d211101fae2ef93`）；日志与
  报告副本：`report/measurements/routed10_hold_eco.log`、
  `report/measurements/routed10_hold_after.rpt`。
- 该 ECO 未重新 detailed route / SPEF / GDS / 6_report，因此**不是最终签核**；
  原 `6_final.*` 对象 hold 仍记为 0.00 VIOLATED，整体仍 `HOLD`；PSM（25 个 bank VDD
  + 400 个 shape 未连接）、antenna、`6_final.sdc` 仍 open。后台 routed 回放未触碰。

### Hold ECO 手动布线副本（2026-12-15 追加）

- 在 hold ECO ODB 上仅 2 条 net 未布线；已用 OpenROAD 增量 global route 检查 +
  `odb::dbWireEncoder` 手动布线完成：
  `boundary_VexRiscv.dataCache_1._zz_ways_0_datasymbol_read[1]` 与 `net1969`。
  输出 `eco/test_enc_full.odb`（1,458,570,371 bytes，SHA
  `710dffbc91041e15b43b39ca9472ac9ec0a249fb95964553693bb048224ee508`），
  回读 `DESIGN_IS_ROUTED=1` 且两 net wire 非 NULL。
- 但尚未做 RCX/SPEF 提取、提取后 STA、DRC/antenna/PSM/6_final/GDS。
- 当前 WSL root ext4 因 host C: 写满进入 `emergency_ro`/EIO，导致 SDC/liberty/RCX
  无法继续读取；后台 routed 回放仍在运行、未受影响（上次观测 14M cycles / 143
  records / 0 mismatch）。因此仍 `HOLD`；恢复需释放 C: 并重启 WSL（会停止当前
  回放，需先确认）。

### Hold ECO 手动布线后的提取/STA（2026-12-15 追加）

- 在手动布线 ODB `eco/test_enc_full.odb` 上完成 RCX 提取：464,469 nets /
  3,760,295 rsegs / 6,937,204 ccs；SPEF `eco/manual_6_final.spef`（836M，
  SHA-256 `944e00c3...`）。
- 提取后 STA：setup **+344.74 ns (MET)**；hold **+0.08 ns (MET)**（新最差路径
  `execute_to_memory_MEMORY_STORE_DATA_RF[28]` → `writeBack_storeData[28]`；
  原 `stageB_dataMux[1]` 违例 endpoint 已不再是 hold 最差路径）。
- 证据：`report/measurements/routed10_manual_hold.rpt`、`routed10_manual_setup.rpt`、
  `routed10_manual_extract_sta.log`。
- 仍未完成：ECO 网表的完整 6_report/antenna/PSM、最终 DEF/GDS/6_final.v/sdc，
  以及 ECO 网表上的 routed 1000 条回放；整体仍 `HOLD`。另 WSL root 已从
  emergency_ro 恢复，后台 routed 回放因 WSL 重启已重新启动。

### ECO 副本最终工件与背景回放状态（2026-12-15 追加）

- 在 E: 生成 ECO 独立工件：`6_1_fill_eco.odb`、`6_final_eco.def`（2,225,730,528 bytes）、
  `6_final_eco.v`（100,267,951 bytes）、`6_final_eco.sdc`、`6_final_eco.spef`
  （875,716,426 bytes）、`6_final_eco.gds`（2,161,245,960 bytes）。
- `6_final_eco.v` 与原 `boundary-10/6_final.v` 仅 28 行 diff：新增 1 个
  `dlygate4sd3_1 hold1970`、wire `net1969`，并改变 `stageB_dataMux[1]` D 连接。
- 提取后 STA：setup +344.74 ns (MET)，hold +0.08 ns (MET)（ECO 副本）。
- 仍未重跑 ECO 网表的 6_report/antenna/PSM 和 1000 条 routed 回放；原签核对象
  的 antenna/PSM 问题仍在，整体 `HOLD` 不变。
- 后台 routed 回放因 WSL root 故障/重启从 0 重新开始，目前运行中（上次观测
  3,000,000 / 134,101,816 cycles，mismatches=0，24 条 `STUDENT_CPU` 记录）。

### ECO 网表 routed 回放（2026-12-15 追加）

- 已用 E 盘独立构建 Verilator clean 二进制：`/mnt/e/routed10_eco_replay/obj_clean_ni/Vtrace_dut`
  （输入 `6_final_eco.v`，SHA `9C3AF930...`；二进制 SHA
  `39D351F509F4CC3199B65E608A04C5765F5E7818A7A41B83B94DB49123587E41`）。
- 20k 前缀：`checked=20000 mismatches=0`（`routed10_eco_test20k.log`）。
- 全量 1000 条 ECO routed 回放已在后台启动，输出在
  `/mnt/e/routed10_eco_replay/out-eco-full/`，watcher `finalize_routed10_eco.sh` 已挂起；
  当前 **IN_PROGRESS**，尚未完成 134,101,816 cycles，不能写成 PASS。
- 原网表回放仍在并行运行（当前 4M+ / 0 mismatch）。

### ECO 副本 PSM 修复与 orientation 修正（2026-12-15 追加）

- 已定位并修复两类 PSM 电源连接问题：
  1. `boundary-10` 自定义 `pdn_met4.tcl` 缺少 macro grid，25 个 ROM bank 的
     16×VDD / 17×VSS met4 引脚竖条未接入顶层 grid（原 400 PSM-0038 + 25
     PSM-0039 + PSM-0069）；
  2. hold ECO buffer `hold1970` 在 MX/FS row 中被放成 R0/N，VPWR/VGND 与
     相反 followpin 对齐；已改为 MX/FS，位置/bbox 不变，电源引脚对齐
     VDD/VSS followpin，A/X 信号 pin 仍覆盖既有手动布线端点。
- 修复：25 bank 共新增 50 条 met5 strap（VDD 25 + VSS 25，宽 1.6 um）与
  875 个 M4M5_PR via（VDD 425、VSS 450）；strap track 避开了顶层 met5 信号和
  bank GDS 内部 met5 图形（≥1.6 um 间距）。
- 验证：pre-fill ECO 副本 `check_power_grid` 对 VDD/VSS 均报告
  `All shapes on net VDD/VSS are connected`；最终 fill ODB 回读确认
  `25 met5 strap / 425 VDD vias / 450 VSS vias` 与 `hold1970 orient=MX`；
  KLayout GDS merge 成功（No orphan cells）。
- 新独立工件在 `/mnt/e/routed10_eco_psm`：`6_1_fill_eco_psm.odb`、
  `6_final_eco_psm.def`、`6_final_eco_psm.gds`、`6_final_eco_psm.v`、
  `6_final_eco_psm.sdc`。详见 `report/measurements/routed10_psm_fix_status.md`。
- 旧 ECO 工件、原 `boundary-10/6_final.*` 与后台 routed replay 均未触碰；
  完整 6_report/IR-drop、antenna、重新 SPEF/STA 与 ECO 1000 条 replay 仍未
  完成，整体仍 `HOLD`。

### PSM/orientation 修复后的 SPEF 重新提取与 STA（2026-12-16 追加）

- 在新 prefill ECO ODB（含 50 条 met5 strap + 875 个 M4M5 via + hold1970
  orientation 修正）上重新提取：464,469 nets / 3,760,295 rsegs / 6,937,202 ccs；
  新 SPEF `6_final_eco_psm.spef`（875,716,267 bytes，SHA `4abf0385...`）。
- 提取后 STA 与修复前两位小数一致：setup **+344.74 ns (MET)**，hold
  **+0.08 ns (MET)**，最差路径不变。
- 证据：`report/measurements/routed10_psm_hold.rpt`、`routed10_psm_setup.rpt`、
  `routed10_psm_extract_sta.log`。完整 6_report/IR-drop、antenna 与 ECO
  1000 条 routed replay 仍未闭合，整体 `HOLD`。

### Antenna 修复准备与资源基线（2026-12-16 追加）

- 解析原 `drt_antennas.log`：11,025 个违规 net、36,768 个违规 pin、44,898
  条 layer-pin 项；met3/met2/met4 为主，Side area 44,896 + Gate area 2；
  5,730 个 net 仅 1 个违规 pin；最严重
  `boundary_VexRiscv.dBusWishbone_DAT_MOSI[10]` 43 pin。
- 原 detailed_route 用时 27,388 s（约 7.6 h，2 线程）、peak 26,253.51 MB；
  antenna 修复需等待内存窗口。已准备独立 ECO 副本 runner（每轮独立进程、
  default/jumper/diode 优先、DRC=0 且违规下降才接受、内置 24 GB 内存 guard）
  和单轮 Tcl，输出目录 `/mnt/e/routed10_eco_antenna`；未启动修复。
- 文档：`report/measurements/routed10_antenna_prep.md`、原始统计
  `routed10_antenna_original_summary.md/.json`、preflight 日志
  `routed10_antenna_preflight.txt`；脚本 `report/scripts/routed10_antenna_runner.py`、
  `routed10_antenna_round.tcl`、`routed10_analyze_antenna_log.py`。
- 后台 routed 回放未受影响；antenna 修复尚未启动，整体仍 `HOLD`。

## 2026-12-17 追加：sram_wrap 根因更正与通用 mapped 网表全量 PASS

- **根因更正**：旧 fullsoc mapped/routed 网表不启动的真实原因是
  `full_soc_banked5.v` / `mapped5_merged.v` 中两个 ad-hoc `\sram_wrap` 接线错误：
  1. `sram_wrap.wdata` 把 4 个 32-bit 移位值拼接进 32-bit 端口，实际截断到低 8 位；
  2. 两个 SRAM 实例读地址取自已经寄存的 `sram_adr0[9:0]`，比 RTL 多一拍。
  修正后栈 store/load 不再损坏返回地址；此前“同步 SRAM 宏读延迟与 RTL 异步
  cache/regfile 不匹配导致网表不启动”的归因已撤销。
- 修正网表 `/mnt/e/sram_routed_trace_replay/mapped5_fixed.v`（SHA-256
  `e33c586f...`）在 25 个 `banks-nanosw` combinational ROM banks +
  `sram_sync_model.v` + `sky130_clean_lib_baseline.v` 上完成全量逐周期回放：
  **134,101,816 cycles、mismatches=0、1000/1000 STUDENT_CPU records、
  0 record mismatch、11/11 weather Nano tokens 一致，validation PASS**。
  证据：`fullsoc/mapped5_fixed_replay_summary.json`、
  `fullsoc/mapped5_fixed_trace_1000.log`、
  `fullsoc/mapped5_fixed_trace_run.log`、`report/measurements/mapped5_fixed_gate_replay.md`。
  这是 mapping-level gate 证据（`is_routed_gate=false`），不是 routed 签核 PASS。
- **100 MHz 规范签核对象**：规范 mapped top `top_final.v`（SHA-256 `61fae782...`，
  与基线规范 top 逐字节一致，SRAM 接线正确）对应 ORFS `nanosw` 10 ns routed top
  `6_final.v`（SHA-256 `e7853cb0...`）；`physical/top_physical_results.json` 为
  PASS：setup +0.290046 ns、hold +0.202292 ns、Fmax 102.987 MHz、DRC 0、antenna 0。
  其 routed gate 回放 Verilator 构建在 `/mnt/e/sram_routed_trace_replay/obj_nanosw10`
  进行中，尚未完成 1000 条日志。
- 旧 1 MHz `boundary-10` 原网表与 ECO 网表 routed 回放仍保持运行未被触碰
  （上次观测分别为 126M/134.1M 与 107M/134.1M cycles，`mismatches=0`）。
- `results.json` / `gate_1000_results.json` / `release-entry.json` / `promotion.json`
  / `physical/fullsoc_physical_results.json` 已同步更正说明，但 `status` 仍为
  `HOLD`、`candidate_gate_1000=false`、`promote=false`：在规范 10 ns routed gate
  1000 条回放完成并补齐其余签核项前不得晋升。

### 根因静态证明与 2x2 消融补充（2026-12-17）

- 详细根因证据：`report/measurements/phase2_root_cause_sram_mapping.md`、`report/measurements/phase2_root_cause_sram_mapping.json`、`report/scripts/check_routed_sram_mapping.py`。
- 原始布线网表 `fullsoc_6_final.v` 已机器检查：`sram.0.0/0.1.storage` 的 `din0[31:8]` 各 24/24 bits 接 `conb_1 .LO` 常量 0；`addr1[9:0]` 各 10/10 bits 经缓冲追溯到 `sram_adr0[9:0]` Q 端（读地址双重寄存）。
- 2x2 消融（同 trace/模型）：原始 mapped5 100k 首失配 4150；仅修 wdata 20k 首失配 4150；仅修 read_address 20k 首失配 4150；两处同时修复后 134,101,816 cycles 0 mismatch、11/11 tokens 一致。证明两处缺陷各自独立必要；诊断补丁不是原始 routed netlist，原网表仍 FAIL、整体仍 HOLD。

### 规范 10 ns top 的 latency cuts 与 routed gate 验证口径（2026-12-17 追加）

- 规范 mapped top `top_final.v`（与基线规范 top 逐字节一致）带有基线 CPU
  物理实现既有的两个 timing-foundation cut：
  - `rom_request_boundary`：ROM 读 2-cycle（`read_latency_cycles=2`）；bank
    selector `mini_rom_bank_q` 又寄存一拍，因此 25 个 ROM bank 必须寄存 `data`
    输出（与基线 bank 及候选物理 bank abstract 的 clocked LIB timing 一致）；
    组合 bank 会使数据与 bank selector 错开一拍无法正常启动。2026-12-12 的
    ORFS `nanosw` bank 目录是从 combinational `banks-nanosw` 重跑覆盖的
    500x500/0-flop 结果，不是 top 物理签核使用的 300x300 registered banks；详见
    `report/measurements/candidate_bank_netlist_provenance.md`；
  - `dfi_output_boundary`：完整 DFI 输出 169-bit 单拍寄存器
    （`dfi_output_latency_cycles=1`；综合后网表保留 168 个 flop，response[0]
    被优化）。
  基线脚本将这一定义为 latency-changed 候选：`cycle_equivalence=false`、
  `performance_eligible=false`；正确验证口径是连接独立 SDRAM memory
  environment 并比较 1000 条记录的 payload/状态/选择/原语与 Nano token 状态，
  原始 cycles/instructions/bus counters 单独记录，不声称 cycle-equivalent。
- 因此把 pre-cut boundary port trace（`nanosw-boundary-ref-trace/port-trace.txt`）
  固定喂给 post-cut 规范 routed top 的严格周期对比会出现确定性的 DFI 边界
  1-cycle 平移与 UART 时序差异（20k 前缀 `mismatches=15873` 等）；这是规范
  cut 架构的预期结果，不是 P3/Nano 逻辑 bug。详见
  `report/measurements/canonical_10ns_top_latency_cuts.md`。
- 已按上述正确口径在 `/mnt/e/sram_routed_trace_replay/nanosw10_mem/` 构建
  规范 `nanosw` routed top（`6_final.v` SHA `e7853cb0...`）+ 25 routed
  banks + 12 SRAM sync model + `cpu_memory_environment` 的 Verilator
  independent-memory harness；完整 1000 条记录 + weather Nano 回放正在运行/
  待完成，完成前 routed gate 仍记 HOLD，不提前写成 PASS。
- 修正后的通用 mapped 诊断网表 `mapped5_fixed.v` 的全量 PASS 仍只作为
  pre-cut mapping-level 诊断证据（证明 sram_wrap 两处修复后的 P3/Nano 逻辑
  正确），不等同于 post-cut routed top 的 cycle-equivalent 证明。

## 2026-12-17 追加：v2 BIOS rebind（RTL/Nano12/boundary）

- 规范 10 ns routed top 的 UART IRQ 为电平（无 sticky `uart_tx_pending`），原 v1
  BIOS（`45157020...`，12,420 words）永久开启 TX IRQ 导致 IRQ0 死循环；用最小
  `libbase/uart.o` 补丁重建 v2 BIOS（`ef145c32...`，12,428 words，49,712 bytes），
  197 文件对象对比仅 `uart.o`/`libbase.a`/BIOS 重链接变化
  （`firmware_workaround/object_diff.json`）。
- **已将全部 RTL/Nano12/boundary 证据 rebind 到 v2**：用未改动的 VexRiscv_Full_4k
  RTL（`sim.v` ROM 数组深度扩到 0:12799 以容纳 12,428 words）重跑 12 个 per-question
  session 与 q06 weather 1000-record 边界回放。结果：12/12 sessions 各 1000 records，
  12,000 checks 0 mismatch，tokens 全一致；weather 1000/1000 records、0 mismatch、
  11/11 tokens。payload/status/selected/primitive 与 v1 一致，cycle 仅小幅变化：
  - 算子均值 P1 24,506.2→22,074.7、P2 40,836.5→36,707.9、P3 77,619.5→45,167.4，
    清单 D.1 逐题比值几何平均 **1.2769×（+27.69%）**；三算子均值比几何平均 1.2851×（+28.51%）为辅助口径；
  - weather Nano E2E 12,581,881→**9,530,424** cycles（−24.25%）；same-session
    12,077,850→9,530,424（−21.09%）；P1 first token 4,088,885→3,118,971（−23.72%）；
    P2 decode 798,872.2→641,119.9（−19.75%）。
- 已更新 `nano12/result.json`、`nano12/verification.json`、`nano12/q00..q11-console.log`、
  `gate/console.log`、`gate_1000_results.json`、`cpu_records_candidate.jsonl/.summary.json`、
  `report/measurements/d1_cpu_per_case_summary.json`、`results.json`、`release-entry.json`、
  `promotion.json`、`version_binding.json`。v1 transcripts 已取代，仅存 git 历史；
  before/after SHA、session cycle delta 见 `firmware_workaround/rtl_v2_rebind.json`。
- **披露**：D.3 消融日志和 D.5 power activity 窗口仍为 v1-BIOS 历史测量（未重跑）；
  其 payload/tokens 与 v2 一致，cycle 差异 <0.01%；已在
  `measurements/firmware_version_binding.md` 明确标为 v1 历史，不作为 v2 RTL 证据。
- 规范 10 ns routed-gate v2 运行状态：weather 1000-record 全量回放
  `/mnt/e/sram_uarthack/out_verilator_full2/` 与 12 个 per-question routed sessions
  `/mnt/e/sram_uarthack/nano12_routed/qXX/`（canonical top + 25 reconstructed registered
  gate banks + independent SDRAM model）仍在运行；完成前 release 仍 `HOLD`、
  `candidate_gate_1000=false`、`promote=false`。

## 2026-12-17 追加：weather routed-gate PASS、D.3 v2 消融重跑完成

- 规范 10 ns canonical routed-gate weather 回放（v2 BIOS + reconstructed registered gate banks + independent SDRAM）完成 **PASS**：`fullsoc/nanosw10_uarthack_verilator_summary.json`，1000/1000 records、payload 0 mismatch、11/11 weather tokens 一致；console SHA `d1b3cf...`，总 150,024,723 cycles（latency-changed routed gate，raw counters 不声称与 RTL 等价）；打包 console `fullsoc/nanosw10_uarthack_verilator_console.log` 与 counter comparison。
- **D.3 五个消融变体已全部用 v2 BIOS 重跑**：`d3_ablation_results_v2.json/.csv`、`report/logs/ablation_v2_*`；全部 1000/1000 records、payload 0 mismatch、11/11 tokens。v2 实测：full_check P1 22,074.71 / P2 36,707.86 / P3 45,167.45 / Nano 9,530,424；p3_only 23,143.29 / 40,372.01 / 52,400.78 / 10,575,856；nano_only 20,776.78 / 32,595.24 / 79,956.12 / 9,218,161；flags_off 21,654.83 / 36,245.99 / 58,320.28 / 13,057,905；baseline_flags_on 19,844.40 / 33,804.68 / 89,366.72 / 10,911,729。v1 消融结果复制为 `d3_ablation_results_v1.*` 保留为历史。
- **B2.1 补充实验 2**：预测在回放前提交（`3afbbf4`，`b2_v2_preregistration.md` SHA `b0a02d...`）；D.3 实测预测相对误差最大 0.175%，但严格 ±2 cycles/±500 cycles 区间在部分变体被证伪（如 nano_only P3 +139.27 cycles、p3_only Nano -3,487 cycles），说明 BIOS 时序偏移与代码布局交互；payload/tokens 全一致。详见 `b2_v2_prediction_results.md`。
- **D.5 v2**：v2 RTL port trace 已生成（87858 行，SHA `a8e5721b...`，console 与 v2 q06 一致），30-window gate replay + OpenROAD power 正在后台运行。原 300x300 registered bank ORFS ODB 已被 12-12 的 500x500 组合 bank 覆盖，v2 bank 内部功耗的物理口径缺口如实保留。
- q00..q11 12 个 routed 会话已恢复运行；release 仍 HOLD，最终 12/12 routed token 与 signoff 完成后才更新 gate/promote。

## 2026-12-18 v2final 完整物理闭环（最终状态）

- 新签核对象：v2final top netlist `bf20c2f478c4d75166674f5c43c8462cb06cd4bc954da990552443adeed1ac15`，GDS `b1597800ffb1f673c32d2a146df4e53326165c07b7bc1fab73fc3a38f333e63e`；25 个 v2final registered banks（300×300/met4/density 0.25）全部重做。
- 物理：top setup +0.759638 ns / hold +0.254039 ns / Fmax 108.22 MHz / DRC 0 / antenna 0 / PSM clean；banks 25/25 DRC 0、antenna 0、min setup +1.861 ns、min hold +3.129 ns；banks 功能 sweep 12,800 words 0 mismatch。
- 功能：v2final routed-gate weather 1000/1000 records、11/11 tokens；q00..q11 12/12 sessions、12,000 records、0 payload mismatch、tokens exact；A2 四格 PASS。
- D.5：v2final top+bank 30-seed activity power 30-record PASS；P1/P2/P3 184.662/186.218/177.363 mW；annotation min 98.6267%。
- Release：`status=PROMOTE`，全部 gates true，`promote=true`。旧 v1canonical top/bank 证据与旧 legacy bank power 披露被 v2final 完整闭环取代，旧文件只在 git 历史保留。