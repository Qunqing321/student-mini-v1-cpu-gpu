# 新 10×10 routed top ECO 预研状态（2026-12-15）

目标：在不修改后台 routed gate 回放所用 `boundary-10/6_final.v` 的前提下，在副本上预研 hold 修复。
当前结论：**hold 尚未修复**，只完成了只读 hold 定位与一次受控中止的 `repair_timing -hold` 尝试；不能写成 PASS。

## 1. 只读 hold 基线（与 `sta_hold.rpt` 一致）

- 工作目录：`/mnt/d/student-mini-v1-cpu-gpu-build/fullsoc-trace-routed10/eco/`
- 报告：`hold_before.rpt`
- 最差路径：
  - startpoint: `boundary_VexRiscv.dataCache_1._zz_ways_0_datasymbol_read[1]$_DFFE_PP_`
  - endpoint: `boundary_VexRiscv.dataCache_1.stageB_dataMux[1]$_DFFE_PN_/D`
  - data arrival = **6.85 ns**
  - data required = **6.85 ns**
  - slack = **0.00 ns (VIOLATED)**（报告两位小数；`repair_timing` 内部 WNS = **-0.001 ns**）
- SPEF 对应连接：`dataCache_1._zz_ways_0_datasymbol_read[1]` 由 `*713668:Q` 直连 `*713748:D`，该 net 仅 1 段电阻 46.902 Ω，总电容 0.0021435 pF，树 Elmore 约 0.00005 ns。
- 该路径没有组合逻辑级，hold 违例来自时钟网络到达差与库 hold 时间；最差捕获时钟经过的 leaf 与发射 leaf 不同。

## 2. `repair_timing -hold` 尝试（在副本/只读 DB 上运行）

- 脚本：`eco/hold_eco.tcl`，日志：`eco/hold_eco.log`
- 读取：`boundary-10/5_2_route.odb`、`5_route.sdc`、`6_final.spef`
- 日志：
  - `TRY_REPAIR_HOLD`
  - `[INFO RSZ-0046] Found 1 endpoints with hold violations.`
  - Iteration 0: `WNS -0.001 ns`, `TNS -0.001 ns`，endpoint 为上述 `stageB_dataMux[1]$_DFFE_PN_/D`
- 在 resizer/legalization 阶段，OpenROAD RSS 从约 5.7 GB 升到约 **13.9 GB** 且继续增长；当时 WSL 还有另一个 8-thread OpenROAD placement 任务，28 GB 内存上限下可用内存余量有限。
- 为保护后台 routed gate 回放（不能冒 OOM/WSL 重启风险），手工终止了这个 ECO 进程（仅 PID 93394，即本 ECO；未触碰后台 `Vtrace_dut` 53089/1621）。
- 因此 **没有生成 `hold_after.rpt` 或 `5_2_route_hold.odb`**，hold 修复结果仍为 open；后台 routed 回放未受影响（继续运行，mismatches=0）。

## 3. 后续可选路径（未执行）

1. 在主机内存空闲时（尤其 placement 任务结束后）重新在副本上跑 `repair_timing -hold`，限制线程/内存并保存修复后 DB/报告。
2. 或针对唯一 endpoint 做定向延迟 ECO（在 `*713668:Q -> *713748:D` 路径插入/替换 delay cell）并重新 detailed route + STA；需要新 DRC/antenna/PSM 完整签核。
3. 无论 hold 是否修好，仍需同时处理 antenna 36,768 pin violations、`PSM-0069 bank_24/VDD`、生成 `6_final.sdc`，并明确 1 MHz 与旧证据条件的差异。

本文件只记录预研事实，不改变 `HOLD` 结论。
