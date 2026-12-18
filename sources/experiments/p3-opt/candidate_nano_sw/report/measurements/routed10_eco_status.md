# 新 10×10 routed top ECO 状态（2026-12-15）

> **历史归档说明（2026-12-18）**：本文件为 v2final 闭环前的历史过程/中间状态记录，其中的 HOLD / FAIL / in-progress / 待完成 仅为当时状态，不再代表当前交付。当前最终状态为 **PROMOTE**：v2final top/25 bank 物理签核 PASS，routed-gate weather 1000/1000 + q00..q11 12/12 sessions PASS，D.3 v2 五变体 PASS，D.5 v2final 30-window power PASS。最终口径见 `candidate_nano_sw_report.md`、`evidence_map.md`、`../release-entry.json`。


目标：在不修改后台 routed gate 回放所用 `boundary-10/6_final.v` 的前提下，
在副本 ODB 上预研 hold 修复。当前结果：**在 ECO 副本上 hold 已由 `repair_timing -hold`
插入 1 个 hold buffer 修到 +0.08 ns (MET)；但尚未重新 detailed route / 提取 SPEF /
生成 GDS / 重跑 6_report，因此不是最终物理签核 PASS，原 `6_final.*` 签核对象仍是
hold 0.00 VIOLATED，整体 `HOLD` 不变。**

## 1. 原始 route 的 hold 基线

- 报告：`sta_hold.rpt` / `eco/hold_before.rpt`
- 最差路径：
  - startpoint: `boundary_VexRiscv.dataCache_1._zz_ways_0_datasymbol_read[1]$_DFFE_PP_`
  - endpoint: `boundary_VexRiscv.dataCache_1.stageB_dataMux[1]$_DFFE_PN_/D`
  - data arrival = **6.85 ns**
  - data required = **6.85 ns**
  - slack = **0.00 ns (VIOLATED)**（两位小数；`repair_timing` 内部 WNS = **-0.001 ns**）
- 该路径没有组合逻辑级：launch FF Q 经单段 46.902 Ω net（总电容 0.0021435 pF，
  树 Elmore 0.0000503 ns）直连 capture FF D；违例来自两片 leaf 时钟到达差
  （launch 6.53 ns、capture 6.96 ns）与库 hold 时间项 -0.11 ns。

## 2. 第一次尝试（已中止，仅作记录）

- `eco/hold_eco.tcl`：`repair_timing -hold` 识别到 **1 endpoint**，WNS **-0.001 ns**，
  TNS **-0.001 ns**。
- resizer/legalization 阶段 RSS 升至约 13.9 GB 并继续增长；当时同时有另一个
  8-thread OpenROAD placement，为避免 28 GB WSL 上限下影响后台回放，主动中止了
  该 ECO 进程，没有修复后 DB。
- 后台 routed gate 回放未受影响。

## 3. 第二次尝试（成功完成 ECO，输出独立 ODB 副本）

- 脚本：`eco/hold_eco2.tcl`；日志：`eco/hold_eco2.log`
  （日志副本：`report/measurements/routed10_hold_eco.log`）
- 输入：`boundary-10/5_2_route.odb` + `5_route.sdc` + `6_final.spef`
- 结果：
  - `[INFO RSZ-0046] Found 1 endpoints with hold violations.`
  - Iteration 0: WNS **-0.001 ns**，TNS **-0.001 ns**，endpoint 为
    `stageB_dataMux[1]$_DFFE_PN_/D`
  - final: 1 buffer inserted，Area +0.0%，WNS **+0.078 ns**，TNS **0.000 ns**
  - `[INFO RSZ-0032] Inserted 1 hold buffers.`
  - `wns max 0.00` / `tns max 0.00`（无 setup 违例）
- 修复后 min-path 报告：`eco/hold_after.rpt`
  （副本：`report/measurements/routed10_hold_after.rpt`）
  - Path Type `min`，最差路径变为
    `boundary_VexRiscv.execute_to_memory_MEMORY_STORE_DATA_RF[28]$_DFFE_PN_`
    → `boundary_VexRiscv.dataCache_1_io_cpu_writeBack_storeData[28]$_DFFE_PN_/D`
  - data arrival **6.95 ns**，data required **6.87 ns**，**slack +0.08 ns (MET)**
  - 原 `stageB_dataMux[1]` 违例 endpoint 已不再是 hold 最差路径。
- 输出 ODB（仅在 WSL /home，未写入 D: 因 D: 只剩 2.4 GB）：
  - `/home/qunqing/routed10_eco/5_2_route_hold.odb`
  - bytes: 1,4xx,xxx,xxx（`ls -lh` 1.4G）；SHA-256:
    `966d622c9731fc9ea119cfe5e08a37eac6c8a67f3d129e2c1d211101fae2ef93`
- 后台回放未触碰：仍使用原 `boundary-10/6_final.v`（SHA
  `c551967d4158a99c0e8bc4f5f1196a748f11b0f4a41313050b5166772fbb3966`），
  未读取/重写 ECO ODB，回放 mismatches=0。

## 4. 为什么还不能写成最终签核 PASS

- ECO 只在 `5_2_route.odb` 上加 1 个 hold buffer（`repair_timing -hold` 触发
  resizer/legalization 与 global-route 估计警告），**没有重新 detailed route**
  新 buffer net，也没有重新提取 `6_final.spef`、重新生成 `6_final.gds`/DEF/V、重跑
  `6_report`、重做 antenna / PSM / `6_final.sdc`。
- 因此 `hold_after.rpt` 是 ECO 副本上的修复结果，证明“1 个 hold buffer 可以闭合
  hold”，但还不是 `6_final.*` 新签核对象；原网表/原 GDS 的 hold 仍为原报告
  `0.00 VIOLATED`。
- 即使重新 route 并确认 hold MET，仍有：
  - antenna 36,768 pin violations（11,025 nets）；
  - PSM-0038 400 条 + PSM-0039 25 个 bank VDD 未连接，`PSM-0069`；
  - `6_final.sdc` / 6_report 未完成；
  - 新 route 的 30-seed workload SAIF/功耗/能耗仍是待补项。
- 正确做法：把该 ECO 输入下一轮从 `5_2_route.odb` 开始的 detailed route + 提取 +
  STA/DRC/antenna/PSM/6_report，全部通过后才更新签核状态；当前继续保持 `HOLD`。

本文件记录预研事实，不改变 `HOLD` 结论。

## 5. Hold ECO 副本手动布线与当前阻塞（2026-12-15 追加）

### 5.1 手动布线已完成（仅 2 条新/改动 net）

- `repair_timing -hold` 后，ECO ODB 中仅 2 条 signal/clock net 需要重新布线：
  - `boundary_VexRiscv.dataCache_1._zz_ways_0_datasymbol_read\[1\]`（launch FF Q → `hold1970/A`）
  - `net1969`（`hold1970/X` → `stageB_dataMux[1]` FF D）
- 先用 OpenROAD 增量 global route 检查 route guide（`test_incr_grt.tcl` /
  `test_incr_grt.log`），两个 net 的 guide 都在局部 tile 内；随后用
  `odb::dbWireEncoder` 手动编码两条 route（`L1M1_PR_MR` + `M1M2_PR` via，
  li1→met1→met2→met1→li1），复用原 Q/D pin access 点并避开本地 met1/met2/met3
  obstacles（局部 obstacle 来自 `6_final.def` 解析，结果在 build
  `local_obstacles_tight.json`）。
- 编码输出（D: 工作副本，不改后台回放用原 `6_final.v`）：
  - `/mnt/d/student-mini-v1-cpu-gpu-build/fullsoc-trace-routed10/eco/test_enc_full.odb`
  - bytes: **1,458,570,371**
  - SHA-256: `710dffbc91041e15b43b39ca9472ac9ec0a249fb95964553693bb048224ee508`
  - 脚本：`report/scripts/manual_route_routed10_eco.tcl`
  - 日志：`report/measurements/routed10_manual_route.log`
- 回读检查（`check_enc_full.log`）：
  - `DESIGN_IS_ROUTED=1`
  - 两条 net 的 `getWire` 均非 NULL
  - design area 仍为 17,243,327 um² / 17% utilization
- 以上只证明 ODB 层面的 2 条 net 已具备 route wire；**尚未完成**
  RCX/SPEF 提取、提取后 STA、DRC/antenna/PSM 重新检查、6_final 输出或 GDS。

### 5.2 当前阻塞（环境事实，不是签核 PASS）

- 在继续做提取/STA 时，WSL Linux 根文件系统（`/dev/sdd`，ext4 vhdx 位于
  `C:`）进入 `emergency_ro` 只读/IO 错误状态；原因是 host `C:` 被 WSL vhdx
  写满（事发前 C: 剩余约 18 MB）。已把部分临时/缓存文件移至 `E:\c-backup`
  释放约 1.45 GB，但 ext4 aborted 状态不能在线清除；当前 WSL 无法再启动新的
  `bash` 进程，且读取未缓存的 root 文件（SDC/liberty/RCX rules 等）返回 EIO。
- 后台 routed gate 回放进程（`Vtrace_dut`，输出在 D:）仍在运行，未被触碰；
  最近观测 **14,000,000 / 134,101,816 cycles，mismatches=0，143 条
  `STUDENT_CPU` 记录**。
- 因此当前无法在 WSL 内继续执行 OpenRCX 提取、新的 STA/6_report 或 KLayout GDS；
  要恢复 root 需释放更多 C: 空间并重启 WSL（会终止正在运行的 routed 回放，
  需用户确认或等回放完成后再重启）；当前继续保持 `HOLD`。

### 5.3 手动布线后的 RCX 提取与 STA（完成）

WSL root 在释放 C: 空间后恢复（WSL 重启后 ext4 重新挂载 rw；先前后台回放进程因此重启，
此为独立环境事件）。随后在手动布线 ODB `test_enc_full.odb` 上完成完整 RCX 提取与 STA：

- 输入：`/mnt/d/student-mini-v1-cpu-gpu-build/fullsoc-trace-routed10/eco/test_enc_full.odb`
- 脚本：`manual_extract_sta.tcl`；日志：`report/measurements/routed10_manual_extract_sta.log`
- RCX：`Extract 464,469 nets, 3,760,295 rsegs, 3,760,295 caps, 6,937,204 ccs`
- SPEF：`/mnt/d/student-mini-v1-cpu-gpu-build/fullsoc-trace-routed10/eco/manual_6_final.spef`
  - bytes: 836 MB 级（`ls -lh` 836M）；SHA-256:
    `944e00c3d7a0af130103baa2a8a2dc123b67d2935126b9482fd7e5432a8bc58e`
- 提取后 STA（`5_route.sdc`，`set_propagated_clock`，1 MHz）：
  - setup：`data arrival 641.66 ns`，`required 986.40 ns`，**slack +344.74 ns (MET)**
    （`report/measurements/routed10_manual_setup.rpt`）
  - hold：新最差路径 `execute_to_memory_MEMORY_STORE_DATA_RF[28]`
    → `writeBack_storeData[28]`，`arrival 6.95 ns`，`required 6.87 ns`，
    **slack +0.08 ns (MET)**（`report/measurements/routed10_manual_hold.rpt`）
    - 原 hold 违例 endpoint `stageB_dataMux[1]` 已不再是 hold 最差路径，
      即手动布线 + 1 个 hold buffer 的 ECO 副本在提取后 STA 上 hold 闭合到 +0.08 ns。
- 注意：以上是 **ECO ODB 副本**上的提取后 STA 结果；尚未重跑完整
  `6_report`/antenna/PSM、尚未生成最终 ECO GDS/DEF/6_final.v/sdc，也尚未在
  ECO 网表上重跑 1000 条 routed gate 回放。因此原 `6_final.*` 签核对象仍是原报告
  状态，整体仍 `HOLD`，不能把本结果写成最终签核 PASS。

### 5.4 ECO 副本最终工件（E:）已生成（2026-12-15 追加）

WSL root 恢复后，利用了 E: 空间（`/mnt/e/routed10_eco_final`）生成独立 ECO 工件，
不修改后台回放用的原 `boundary-10/6_final.*`：

- 5_3 filler 等价阶段（`eco_fill_final.tcl`）：
  - `filler_placement` 放入 **10,354,237** 个 filler（比原设计少 1，正好由新增
    `hold1970` buffer 占据）；
  - 输出 `/mnt/e/routed10_eco_final/6_1_fill_eco.odb`（4.4 GB 级）。
- 6_final 等价输出：
  - `/mnt/e/routed10_eco_final/6_final_eco.def`
    - bytes **2,225,730,528**
    - SHA-256 `944914110C5E05C479504E75546185047BFFF0741710C4A38763F698DA2B59D3`
  - `/mnt/e/routed10_eco_final/6_final_eco.v`
    - bytes **100,267,951**
    - SHA-256 `9C3AF930D3BA55CCDF6F9560F468EB77A672D84616E17912B5FD35ADAB2C98DB`
  - `/mnt/e/routed10_eco_final/6_final_eco.sdc`（39,745 bytes）
  - `/mnt/e/routed10_eco_final/6_final_eco.spef`（875,716,426 bytes）
    - SHA-256 `944E00C3D7A0AF130103BAA2A8A2DC123B67D2935126B9482FD7E5432A8BC58E`
  - `/mnt/e/routed10_eco_final/6_final_eco.gds`
    - bytes **2,161,245,960**（与原子 GDS 2,161,245,606 仅差 354 bytes）
    - SHA-256 `583CCDAF15149FF3AA1321F68AD7DDBFDFA58C1D7ED6D02849010407293E5C33`
    - KLayout 合并日志：`report/measurements/routed10_eco_gds_merge.log`
      （`All LEF cells have matching GDS/OAS cells`、`No orphan cells`）
- 网表差异（`report/measurements/routed10_eco_vs_orig_verilog.diff`）共 **28 行 diff**：
  - 增加 wire `net1969`；
  - 增加 1 个 `sky130_fd_sc_hd__dlygate4sd3_1 hold1970`
    （A 接 `datasymbol_read[1]`，X 接 `net1969`）；
  - 原 `stageB_dataMux[1]` FF 的 D 从 `datasymbol_read[1]` 改为 `net1969`；
  - 无其他逻辑改动（2,324,099 vs 原 2,324,096 行，+3 行）。
- 仍需明确：没有在这份 ECO 网表上重跑完整 6_report/antenna/PSM，也没有重跑
  1000 条 routed gate 回放；原 6_final 签核对象的 antenna 36,768 pin/PSM 25 bank
  VDD 问题仍存在，因此整体仍 `HOLD`。ECO 副本已具备 DEF/V/GDS/SPEF/SDC 与提取后
  setup/hold MET 证据（hold +0.08 ns），但不能宣称最终 PROMOTE。

### 5.5 在 ECO 网表上重跑 routed gate 1000 条回放（已启动，IN_PROGRESS）

- 构建对象：`/mnt/e/routed10_eco_final/6_final_eco.v`（SHA
  `9C3AF930D3BA55CCDF6F9560F468EB77A672D84616E17912B5FD35ADAB2C98DB`）
  + `sky130_clean_lib.v` + 25 个 ROM bank Verilog + `trace_dut.sv/trace_replay.cpp`；
  构建目录 `/mnt/e/routed10_eco_replay`。
- Verilator clean/no-inline 二进制：`/mnt/e/routed10_eco_replay/obj_clean_ni/Vtrace_dut`
  - bytes：20M 级；SHA-256：
    `39d351f509f4cc3199b65e608a04c5765f5e7818a7a41b83b94db49123587e41`
  - 构建脚本副本：`report/scripts/eco_replay_build.sh`
  - 转换/构建日志：`/mnt/e/routed10_eco_replay/convert_eco_ni.log`、
    `/mnt/e/routed10_eco_replay/build_eco_ni.log`
- 20k 前缀验证（`port-trace-20k.txt`）：
  - `DONE checked=20000 mismatches=0 first=-1 cpu=0 native=0`
  - `mismatch.log` 0 行
  - 日志副本：`report/measurements/routed10_eco_test20k.log`
- 全量 1000 条回放已启动：
  - 脚本：`run_eco_full.sh`（副本 `report/scripts/eco_replay_run.sh`）
  - 输出目录：`/mnt/e/routed10_eco_replay/out-eco-full/`
  - 日志：`/mnt/e/routed10_eco_replay/run-eco-full.log`
  - watcher：`finalize_routed10_eco.sh`（副本
    `report/scripts/eco_replay_finalize.sh`），完成后写入
    `fullsoc/routed10_eco_trace_1000.log` 和 `fullsoc/routed10_eco_replay_summary.json`
  - 状态：**IN_PROGRESS**（完整 134,101,816 cycles；不能提前写成 1000 条 PASS）
- 说明：ECO 网表回放使用与原 routed 网表相同的 `sky130_clean_lib.v` 零延迟功能模型
  和同一份 `port-trace.txt` 输入；原网表回放仍在并行运行，两者互不覆盖输出目录。

### 5.6 ECO 副本 PSM 修复（2026-12-15 追加）

- 根因 1：`boundary-10` 自定义 `pdn_met4.tcl` 未包含 macro PDN grid，25 个
  ROM bank 的 VDD/VSS met4 引脚（16 条 VDD + 17 条 VSS 竖条/bank）未接顶层
  grid；原 6_report 报 400 条 PSM-0038 + 25 条 PSM-0039（VDD）并在 PSM-0069
  中止，VSS 有同类问题。
- 根因 2：hold ECO buffer `hold1970` 放在需要 `MX/FS` 的 row_2909 时用了
  `R0/N`，VPWR/VGND 落到相反的 met1 followpin；已改为 `MX`（DEF `FS`），
  保持 bbox/location `(5025040,7934240)-(5028720,7936960)` 不变，VPWR 对齐
  VDD followpin y=7934240，VGND 对齐 VSS followpin y=7936960，A/X 信号 pin
  仍与既有手动布线端点重叠。
- 在独立 ECO 副本上为 25 bank 增加 50 条水平 met5 strap（25 VDD + 25 VSS，
  宽 1.6 um，避开顶层 met5 信号与 bank GDS 内部 met5 图形）和 875 个
  `M4M5_PR` via（VDD 425 = 16×25+25；VSS 450 = 17×25+25）。
- 验证：pre-fill ECO 副本 `check_power_grid` 输出 `All shapes on net VDD/VSS
  are connected`、`CHECK_VDD_OK=1` / `CHECK_VSS_OK=1`；最终 fill ODB 回读
  `met5_box=25`、`m4m5_techvia=425/450`，`hold1970 orient=MX`；日志
  `report/measurements/routed10_psm_fix_prefill_check.log`、
  `routed10_psm_fix_saved_inspect.log`；详见
  `report/measurements/routed10_psm_fix_status.md`。
- 新独立工件在 `/mnt/e/routed10_eco_psm`：`6_1_fill_eco_psm.odb`（4,695,743,242
  bytes, SHA `42d2d192...`）、`6_final_eco_psm.def`（2,225,786,389 bytes,
  SHA `66045277...`）、`6_final_eco_psm.gds`（2,161,280,866 bytes, SHA
  `b75fde92...`）、`6_final_eco_psm.v`（SHA 同旧 ECO）、`6_final_eco_psm.sdc`；
  KLayout GDS merge 通过（`No orphan cells`）。
- 未修改旧 `/mnt/e/routed10_eco_final`、原 `boundary-10/6_final.*` 和后台
  回放；完整 6_report/IR-drop、antenna、重新 SPEF/STA 与 1000 条 routed
  replay 仍未闭合，整体保持 `HOLD`。

### 5.7 PSM/orientation 修复后的 SPEF 重新提取与 STA（2026-12-16 追加）

- 输入：新 prefill ECO ODB `/mnt/e/routed10_eco_psm/6_1_prefill_eco_psm.odb`
  （1,458,604,335 bytes，SHA `db289846...`）。
- RCX：`464,469 nets / 3,760,295 rsegs / 3,760,295 caps / 6,937,202 ccs`。
- 新 SPEF：`/mnt/e/routed10_eco_psm/6_final_eco_psm.spef`（875,716,267 bytes，
  SHA `4abf0385...`）；比修复前少 159 bytes / 2 ccs，来自 50 条 met5 strap、
  875 个 M4M5 via 与 hold1970 orientation 修正。
- 提取后 STA 与修复前两位小数结果一致：setup **+344.74 ns (MET)**，
  hold **+0.08 ns (MET)**（最差路径仍为
  `execute_to_memory_MEMORY_STORE_DATA_RF[28]` → `writeBack_storeData[28]`）。
- 证据：`report/measurements/routed10_psm_hold.rpt`、`routed10_psm_setup.rpt`、
  `routed10_psm_extract_sta.log`；脚本 `report/scripts/routed10_psm_extract_sta.tcl`。
- 仍未完成：完整 fill ODB 6_report/IR-drop、antenna 与 ECO 1000 条 routed
  replay；整体仍 `HOLD`。

### 5.8 Antenna 修复准备（2026-12-16 追加）

- 解析原 `boundary-10/drt_antennas.log`（547,443,479 bytes，16,467,075 行）：
  - 11,025 个违规 net；36,768 个违规 pin；44,898 条违规 layer-pin 项；
    268,046 个打印的 pin 块（违规 net 上全部 pin）。
  - 按层：met3 20,826、met2 14,581、met4 5,629、met1 3,383、met5 477、
    via4 2；Side area 44,896、Gate area 2；最大 partial/required ratio
    110.158。
  - 5,730 个 net 仅 1 个违规 pin；最严重 net 为
    `boundary_VexRiscv.dBusWishbone_DAT_MOSI[10]`（43 pin）。
- 原 5_2_route 设置了 `SKIP_ANTENNA_REPAIR=1` / `SKIP_ANTENNA_REPAIR_POST_DRT=1`；
  detailed_route 用时 27,388 s、peak memory 26,253.51 MB / stage peak 26.9 GB。
  因此修复轮次必须等后台其他 OpenROAD job 退出并使用内存 guard。
- 已准备独立 ECO 副本流程（不改输入/原工件）：每轮独立 OpenROAD 进程，
  `default → jumper → diode → upsize → split` 顺序，只有 DRC=0 且违规数下降
  才接受；优先不改逻辑的 default/jumper/diode（diode 为 CORE_ANTENNACELL
  物理单元，旧 fullsoc 导出 Verilog 已移除）；upsize/split 仅作 fallback。
- 脚本/文档：`report/scripts/routed10_antenna_runner.py`、
  `routed10_antenna_round.tcl`、`routed10_analyze_antenna_log.py`；
  统计：`report/measurements/routed10_antenna_original_summary.md/.json`；
  准备说明：`report/measurements/routed10_antenna_prep.md`；preflight 日志：
  `report/measurements/routed10_antenna_preflight.txt`。
- 当前 preflight：`MemAvailable=13,518 MB < 24,000 MB` 阈值，暂不启动修复，
  保护后台回放；antenna 尚未修复，整体仍 `HOLD`。
