# Antenna 修复准备（boundary-10 ECO 副本，2026-12-16）

> **历史归档说明（2026-12-18）**：本文件为 v2final 闭环前的历史过程/中间状态记录，其中的 HOLD / FAIL / in-progress / 待完成 仅为当时状态，不再代表当前交付。当前最终状态为 **PROMOTE**：v2final top/25 bank 物理签核 PASS，routed-gate weather 1000/1000 + q00..q11 12/12 sessions PASS，D.3 v2 五变体 PASS，D.5 v2final 30-window power PASS。最终口径见 `candidate_nano_sw_report.md`、`evidence_map.md`、`../release-entry.json`。


状态：**准备完成，尚未启动 antenna 修复**。本阶段只解析原报告、准备独立
ECO 副本上的修复脚本和内存保护；不改动后台 routed 回放、不修改原
`boundary-10/6_final.*` 及界面 ECO 工件。

## 1. 输入与当前问题

- 修复输入 ODB（推荐，pre-fill 目录，已含 hold ECO、手动 2-net 布线、PSM
  修复与 hold1970 orientation 修正）：
  `/mnt/e/routed10_eco_psm/6_1_prefill_eco_psm.odb`
  - 1,458,604,335 bytes
  - SHA-256 `db2898467c55369b26c82254a2c395fd239d5b721fe136f8cb2a126a952b3df3`
- 原始 `boundary-10` 的 5_2_route 配置设置了
  `SKIP_ANTENNA_REPAIR=1` 与 `SKIP_ANTENNA_REPAIR_POST_DRT=1`，因此 detailed
  route 后没有执行 antenna 修复；原 `5_2_route.json` 中
  `detailedroute__antenna_diodes_count = -1`，
  `antenna__violating__nets = 11025`，`antenna__violating__pins = 36768`。
- 原报告：`boundary-10/drt_antennas.log`（547,443,479 bytes，16,467,075 行）。

## 2. 原报告精确统计（解析脚本：`routed10_analyze_antenna_log.py`）

- `Net:` 块：**11,025** 个（与 metric violating nets 一致）
- `Pin:` 块打印总数（违规 net 上的所有引脚）：**268,046**
- 带至少一条 `(VIOLATED)` ratio 的违规引脚：**36,768**（与 metric pin violations 一致）
- 违规 layer-pin 项：**44,898**
  - Side area：44,896
  - Gate area：2（均在 via4）
- 最大 partial/required ratio：**110.1579**

| layer | 违规项数 | 违规 pin 数 | 最大 partial/required | 平均 ratio |
|---|---:|---:|---:|---:|
| met3 | 20,826 | 20,826 | 58.885 | 3.985 |
| met2 | 14,581 | 14,581 | 50.357 | 2.329 |
| met4 | 5,629 | 5,629 | 110.158 | 3.348 |
| met1 | 3,383 | 3,383 | 14.793 | 1.564 |
| met5 | 477 | 477 | 47.449 | 4.658 |
| via4 | 2 | 2 | 2.540 | 1.917 |

- 违规最多的 master：`nor2_1` 17,942 pin、`clkbuf_1` 5,272、`edfxtp_1` 4,045、
  `mux4_2` 3,321、`buf_1` 854、`nand2_1` 850、`buf_2` 543。
- 违规 net 的违规 pin 数分布：
  - 1 pin：5,730 nets
  - 2–10 pins：858 / 583 / 541 / 540 / 650 / 537 / 501 / 451 / 515 nets
  - 11+ pins：约 100 nets
  - 最严重单 net 为 `boundary_VexRiscv.dBusWishbone_DAT_MOSI[10]`（43 个违规
    pin，总 pin 数 2,054）；其次为同总线 `DAT_MOSI[*]` 其他位（18–33 个违规
    pin）以及 `build_soc_coursesimsoc_data_port_dat_w[*]`（最高 26 个违规 pin）。
- 结论：违规集中在高扇出总线的长 single-layer 金属岛（met2/met3/met4 为主），
  并有大量单 pin 小 net；预计 `repair_antennas` 会插入大量 diode/jumper，
  后续 detailed route 需要重新收敛且资源消耗大。

## 3. 原 route 资源基线（必须用于排期）

来自 `boundary-10/5_2_route.log` 与 `5_2_route.json`：

- detailed_route 本身 **27,388 秒**（约 7 小时 36 分；DRT 内部 elapsed 07:12:37），
  两线程；
- DRT peak memory **26,253.51 MB**；整个 5_2_route stage peak
  **26,883,596 KB**（约 26.9 GB）；
- final route DRC 0，没有 antenna 修复过。

因此在本机 WSL 总内存 28,065 MB 下，antenna 修复轮次必须等后台其他 OpenROAD
job 退出，且严格使用内存 guard；否则可能 OOM 并影响后台 routed 回放。

## 4. 已准备的修复流程

参考旧 fullsoc 已验证可用的 `fullsoc_antenna.py` + `antenna_round.tcl`：

- 每轮使用独立 OpenROAD 进程（避免内存累积），加载输入 routed ODB，
  不改输入文件；
- 设置信号布线层 `met1-met5`；不需要 liberty/STA；
- 先 `check_antennas`，若为 0 直接跳过；
- 模式顺序：**default → jumper → diode → upsize → split**
  - `default`：`repair_antennas -allow_congestion`（diode + jumper）
  - `jumper`：`-jumper_only`（只改金属/跳线，不改逻辑）
  - `diode`：`-diode_only`（插入天线二极管）
  - `upsize`：提高 drive strength（改动 cell master）
  - `split`：插入 `buf_2` 缓冲器拆分长 net（改动 cell 与网表连接）
- 每个模式都跑 `detailed_route -output_drc ... -droute_end_iter 64`；
  **只有 DRC=0 且 antenna 违规数下降的候选才会被接受**，并写入
  `/mnt/e/routed10_eco_antenna/rounds/`；状态写入
  `/mnt/e/routed10_eco_antenna/antenna_run_state.json`。
- 优先使用 `default/jumper/diode`；它们不改变功能逻辑。旧 fullsoc 实测
  diode 可作为 `CORE_ANTENNACELL` 物理单元在最终 Verilog 导出时移除
  （旧 fullsoc `6_final.def` 含 9,742 个 diode_2，`6_final.v` 0 个）。
  `upsize/split` 作为仅在 default 轮次停滞时的 fallback；若使用需记录
  网表差异并重新评估回放。
- 旧 fullsoc 参考：default 轮次 1–7 将违规从 930 降到 1，最后 upsize
  轮次达到 0；但旧 fullsoc 规模约 208k cells、peak memory ~8 GB，不能直接
  套用为本 10×10 484k-cell top 的资源预期。

## 5. 已准备脚本与工作区

工作区（E:）：`/mnt/e/routed10_eco_antenna`

- `antenna_original_summary.json` / `.md`：原 36,768 pin 违规解析统计
- 运行脚本（仓库 `report/scripts/`）：
  - `routed10_antenna_runner.py`：按轮次、模式下发生 OpenROAD，含内存 guard
  - `routed10_antenna_round.tcl`：单轮 repair + detailed_route + check_antennas
  - `routed10_analyze_antenna_log.py`：报告解析器
- 当前 preflight 结果（尚未启动修复）：
  - `MemTotal=28065 MB`，`MemAvailable=13488 MB < 24000 MB` →
    `PREFLIGHT_WARN: do not launch now`（后台其他 OpenROAD job 仍在运行）

实际启动命令（等内存空闲后）：

```bash
python3 /mnt/d/student-mini-v1-cpu-gpu/sources/experiments/p3-opt/candidate_nano_sw/report/scripts/routed10_antenna_runner.py \
  --preflight
# 确认内存窗口后再串行启动：
python3 /mnt/d/student-mini-v1-cpu-gpu/sources/experiments/p3-opt/candidate_nano_sw/report/scripts/routed10_antenna_runner.py \
  --input /mnt/e/routed10_eco_psm/6_1_prefill_eco_psm.odb \
  --workdir /mnt/e/routed10_eco_antenna \
  --max-rounds 8 --threads 2 --min-avail-mb 24000 \
  > /mnt/e/routed10_eco_antenna/runner.log 2>&1
```

## 6. Antenna 清零后的必要收尾

1. 在 accepted ODB 上确认 `check_antennas == 0`、signal DRC == 0；
2. 重新 filler placement（输入是 prefill ODB，新增 diode/buffer 需要重新填补）；
3. 重新生成 DEF/V/GDS；如使用 `upsize/split`，核对网表 diff 与回放影响；
4. 重新检查 PSM 连通性（DRT/antenna 改动后确认 50 strap/875 via 保留）；
5. 重新提取 SPEF/STA、重跑完整 6_report/IR-drop；
6. 更新版本绑定与证据；后台 ECO/原网表回放继续独立运行，完成 1000 条后
   再独立核验。

整体状态仍为 **HOLD**；本文件只记录 antenna 准备，不代表 antenna 已修复。

## 7. 已启动状态（2026-12-16 18:15）

- 已启动独立 ECO 副本 antenna runner：round 1 `default` 模式；
  输入 `/mnt/e/routed10_eco_psm/6_1_prefill_eco_psm.odb`；
  输出 `/mnt/e/routed10_eco_antenna/rounds/`；日志
  `/mnt/e/routed10_eco_antenna/logs/`、`runner.log`。
- 保护后台 routed 回放的措施：
  - antenna OpenROAD 子进程 nice=5、`oom_score_adj=1000`；
  - 每 5 秒检查 `/proc/meminfo`，`MemAvailable < 2500 MB` 时主动终止
    antenna 子进程（runner 返回 7），不会触碰 `Vtrace_dut`；
  - 每轮启动前仍要求 `MemAvailable >= 24000 MB`；
  - `--threads 2`，机器共 16 CPU，两个 routed 回放仍各占约 99.9% CPU。
- 启动观测：两个 routed 进程（PID 938/6841）持续运行、`mismatches=0`；
  antenna round 1 已加载输入并处于运行中；当前内存 guard 生效。

## 8. Round 1 default 失败与 jumper-only 重试（2026-12-16）

- Round 1 `default` 模式于 18:15:08 启动，19:57:44 失败（6155.6 秒）：
  - 初始 antenna violations 为 11025 nets（36768 pins）；
  - `repair_antennas` 已成功插入 78,060 个 diodes 并 legalize 1836 cells；
  - 随后在 `repair_antennas` 内部 3D maze routing 报
    `[ERROR GRT-0183] Net _0943571_: heap underflow during 3D maze routing`，
    OpenROAD 返回码 1；未生成输出 ODB。
  - 失败日志保留：
    `report/measurements/routed10_antenna_round1_default_failed.log`。
- 失败期间内存 guard 未触发（`hard_memory_abort=false`），两个 routed 回放
  始终正常运行且 mismatches=0。
- 已在同一 PSM/orientation 修复的 prefill ODB 上启动 `jumper_only` 重试
  （19:59:43 启动）：仅做金属 jumper，不插入 78k diode；沿用 nice=5、
  `oom_score_adj=1000`、2.5 GB hard guard 和 threads=2。

## 9. Jumper-only Round 1 触发硬内存保护（2026-12-16）

- `jumper_only` 重试于 19:59:43 启动，运行 6372.1 秒后在 DRT track
  assignment 阶段触发硬内存保护：
  - 日志：`HARD MEMORY GUARD: MemAvailable=2467 MB < 2500 MB; terminating antenna OpenROAD`
  - 返回码 -15（主动 SIGTERM），未生成输出 ODB。
  - 触发时 DRT 初始化 memory=19,409.89 MB、peak=19,480.82 MB；当时另有
    外部 `global_place.tcl` 任务占用约 5.5 GB，导致可用内存继续下降。
  - 这是保护机制按预期工作：两个 routed 回放进程全程存活、CPU 约 99.9%、
    mismatch=0。
- 失败/中断日志：`report/measurements/routed10_antenna_round1_jumper_guard.log`。
- 后续：等待外部大内存 OpenROAD 任务退出、`MemAvailable` 重新满足 guard 后
  再启动 jumper 重试；当前不强行并行，避免影响 routed 回放。
