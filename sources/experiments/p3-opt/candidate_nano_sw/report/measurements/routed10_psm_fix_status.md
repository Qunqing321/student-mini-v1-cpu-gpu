# ECO 副本 PSM 修复状态（2026-12-15）

> **历史归档说明（2026-12-18）**：本文件为 v2final 闭环前的历史过程/中间状态记录，其中的 HOLD / FAIL / in-progress / 待完成 仅为当时状态，不再代表当前交付。当前最终状态为 **PROMOTE**：v2final top/25 bank 物理签核 PASS，routed-gate weather 1000/1000 + q00..q11 12/12 sessions PASS，D.3 v2 五变体 PASS，D.5 v2final 30-window power PASS。最终口径见 `candidate_nano_sw_report.md`、`evidence_map.md`、`../release-entry.json`。


目标：在不触碰后台 routed gate 回放进程、不修改原
`boundary-10/6_final.*` 及 `/mnt/e/routed10_eco_final` 旧 ECO 工件的前提下，
在独立 ECO 副本上修复 PSM 电源连接失败。

当前状态：**PSM 连通性修复已在 ECO 副本上完成并通过 `check_power_grid` 检查；
最终 fill ODB/DEF/GDS/V/SDC 已重新生成到 E: 独立目录；完整 `6_report`
（含 IR-drop）与 antenna 尚未重跑，整体仍保持 `HOLD`。**

## 1. 根因

### 1.1 25 个 ROM bank 的 VDD/VSS 宏引脚未接入顶层电源网格

- 原 `boundary-10` 使用自定义 `pdn_met4.tcl`，只定义了标准单元 met1/met4
  grid，**没有定义平台 `pdn.tcl` 中的 macro grid**。
- 每个 `student_mini_cpu_rom_bank_00..24` 有 16 条 met4 VDD 竖条、17 条
  met4 VSS 竖条（宽 1.6 um，局部 y=21.52..478.96 um）；顶层 met4 竖条在
  bank 区域被 macro obstruction 截断，且与 macro pin 的 x 相位不同。
- 因此原 `6_report.log` 报出 400 条 `PSM-0038`（16×25 met4 VDD shape
  未连接）+ 25 条 `PSM-0039`（`bank_00/VDD`..`bank_24/VDD`），并因 VDD
  失败在 `PSM-0069` 中止；VSS 具有同类结构问题。

### 1.2 Hold ECO buffer `hold1970` 的 orientation 错误

- Hold ECO 在验证 PSM 时额外暴露出：`hold1970`（`sky130_fd_sc_hd__dlygate4sd3_1`）
  原以 `R0/N` 放在需要 `MX/FS` 的 row_2909（row bbox y=7934240..7936960，
  VDD followpin y=7934240，VSS followpin y=7936960）。
- 这导致其 VPWR 落到 y=7936720..7937200（VSS followpin）而 VGND 落到
  y=7934000..7934480（VDD followpin），两电源引脚均未按 net 接入，且与
  相反 followpin 重叠。
- 修复：保持 cell bbox/location 不变，将 `hold1970` 改为 `MX`（DEF `FS`），
  `setLocation 5025040 7934240`。修复后 VPWR 位于 y=7934000..7934480
  （与 VDD followpin 对齐），VGND 位于 y=7936720..7937200（与 VSS followpin
  对齐）。
- `hold1970` 的 A/X pin 与既有手动布线端点仍保持几何重叠：A pin bbox
  y 从 7935295..7935855 变为 7935345..7935905（+0.05 um），A 端 li1 落点
  y=7935430 仍在其内；X pin 整体 y 覆盖仍为 7934495..7936705，端点
  y=7936450 仍在其内。逻辑网表不变。

## 2. PSM 修复内容

在独立 ECO fill ODB 副本上，对 25 个 bank 的 VDD/VSS 分别添加：

- **50 条水平 met5 strap**（25 条 VDD + 25 条 VSS，宽 1.6 um，对齐 met5
  track）：从各 bank 的 macro pin 区域水平延伸到 bank 外侧最近的连续
  顶层 met4 电源竖条；
- **875 个 M4M5_PR via**：
  - VDD：425 = 16×25 个 macro pin via + 25 个顶层 stripe via；
  - VSS：450 = 17×25 个 macro pin via + 25 个顶层 stripe via；
- strap 的 track 选择同时避开了顶层 met5 信号几何与各 bank GDS 内部 met5
  图形，均保持至少 1.6 um 间距（规划见 `routed10_psm_strap_plan.json`）。

## 3. 验证

### 3.1 Pre-fill ECO 副本 `check_power_grid`

在套用同一组 PSM strap/via + `hold1970` orientation 修复后的 pre-fill ECO
ODB 上运行 `check_power_grid -net VDD/VSS`：

- `[INFO PSM-0040] All shapes on net VDD are connected.` → `CHECK_VDD_OK=1`
- `[INFO PSM-0040] All shapes on net VSS are connected.` → `CHECK_VSS_OK=1`
- 无 `PSM-0038`/`PSM-0039`/`PSM-0069`；
- 日志：`report/measurements/routed10_psm_fix_prefill_check.log`；
- 脚本：`report/scripts/routed10_psm_check_prefill.tcl`。

### 3.2 最终 fill ODB 回读检查

从新生成的 `6_1_fill_eco_psm.odb` 回读：

- `hold1970 orient=MX loc=5025040 7934240 bbox=(5025040,7934240)-(5028720,7936960)`；
- VPWR bbox `(5025040,7934000)-(5028720,7934480)`，VGND bbox
  `(5025040,7936720)-(5028720,7937200)`；
- VDD：`met5_box=25`, `m4m5_techvia=425`；
- VSS：`met5_box=25`, `m4m5_techvia=450`；
- 日志：`report/measurements/routed10_psm_fix_saved_inspect.log`。

### 3.3 新 DEF / GDS

- 新 DEF（`6_final_eco_psm.def`）中 `hold1970` 已为
  `+ PLACED ( 5025040 7934240 ) FS`；
- SPECIALNETS 中存在 50 条 `met5` strap 与 875 个 `M4M5_PR` via 线段；
- KLayout DEF->GDS 合并成功：`All LEF cells have matching GDS/OAS cells`、
  `No orphan cells in the final layout`（日志见
  `report/measurements/routed10_psm_fix_gds_merge.log`）。

## 4. 新独立工件（E:，不覆盖旧 ECO 与原签核对象）

目录：`/mnt/e/routed10_eco_psm`

| 文件 | bytes | SHA-256 |
|---|---:|---|
| `6_1_fill_eco_psm.odb` | 4,695,743,242 | `42d2d192e3f84741488f07d1ec26f1487a40660eb1ae77c75b6d0642d3477255` |
| `6_final_eco_psm.def` | 2,225,786,389 | `66045277c776eea274dab215a4360c3c2300d84391a0f9ed4d731ec4fc9005b8` |
| `6_final_eco_psm.gds` | 2,161,280,866 | `b75fde92c06f797de48f11a98d27c1be90de9c1b59fa71f429eaabf3c1d63361` |
| `6_final_eco_psm.v` | 100,267,951 | `9c3af930d3ba55ccdf6f9560f468eb77a672d84616e17912b5fd35adab2c98db` |
| `6_final_eco_psm.sdc` | 39,745 | `487c2a23780a50f32f7c053186a45dacd5d2c40d9ff621a52146db91416a9d19` |

- 新 Verilog 与原 ECO `6_final_eco.v` 相同（逻辑未改动）；
- 原有 `/mnt/e/routed10_eco_final/*`、原 `boundary-10/6_final.*` 和后台
  回放输出均未修改。

## 5. 仍未闭合 / 保持 HOLD

- 尚未在最终 fill ODB 上重跑完整 `6_report`（含 RCX 提取、`analyze_power_grid`
  IR-drop 与 `6_final.sdc` 生成）；本次 PSM 结论限定为 ECO 副本电源连通性
  `check_power_grid` 通过；
- Antenna 仍为开放项（原 36,768 pin violations / 11,025 nets）；
- ECO routed gate 1000 条回放仍在后台运行，未完成；
- 原 `boundary-10/6_final.*` 签核对象未修改，整体 `HOLD` 不变。

## 6. PSM/orientation 修复后的重新提取与 STA（2026-12-16）

- 输入：`/mnt/e/routed10_eco_psm/6_1_prefill_eco_psm.odb`
  （1,458,604,335 bytes，SHA-256
  `db2898467c55369b26c82254a2c395fd239d5b721fe136f8cb2a126a952b3df3`）。
- RCX：`Extract 464,469 nets, 3,760,295 rsegs, 3,760,295 caps, 6,937,202 ccs`。
- SPEF：`/mnt/e/routed10_eco_psm/6_final_eco_psm.spef`
  - bytes：875,716,267
  - SHA-256：`4abf03854a18526a646ab2c2d3a8f1d9a5de347d175a0042f106084a0dbf5f7a`
  - 相对修复前 SPEF（875,716,426 bytes，ccs 6,937,204）少 159 bytes / 2 ccs，
    来自新增 50 条 met5 strap、875 个 M4M5 via 与 `hold1970` orientation 更新。
- 提取后 STA（`5_route.sdc`，1 MHz，`set_propagated_clock`）：
  - setup：arrival 641.66 ns，required 986.40 ns，**slack +344.74 ns (MET)**；
    最差起点 `boundary_VexRiscv.dBusWishbone_DAT_MOSI[19]$_DFFE_PP_`，
    终点 `data_mem_grain14[151][3]$_DFFE_PP_`；
  - hold：arrival 6.95 ns，required 6.87 ns，**slack +0.08 ns (MET)**；
    最差路径 `execute_to_memory_MEMORY_STORE_DATA_RF[28]` →
    `dataCache_1_io_cpu_writeBack_storeData[28]`；
  - 与修复前 STA 数值和最差路径一致。
- 证据：`report/measurements/routed10_psm_hold.rpt`、
  `routed10_psm_setup.rpt`、`routed10_psm_extract_sta.log`；
  脚本：`report/scripts/routed10_psm_extract_sta.tcl`。
- 仍未闭合：完整 fill ODB `6_report`/IR-drop、antenna 与 ECO 1000 条 routed
  gate replay；整体仍 `HOLD`。
