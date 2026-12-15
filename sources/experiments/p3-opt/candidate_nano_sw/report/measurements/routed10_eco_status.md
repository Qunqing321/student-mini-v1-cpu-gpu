# 新 10×10 routed top ECO 状态（2026-12-15）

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
