# Mapped gate replay correction and full-trace PASS（2026-12-17）

## 1. 旧结论更正

此前 `fullsoc_physical_results.json` / `CORRECTION.md` 把旧 fullsoc mapped/routed
netlist 不能启动归因于“同步 SRAM 宏读延迟与 RTL 异步 cache/regfile 不匹配”。
该归因不准确：**失败来自 `full_soc_banked5.v` / `mapped5_merged.v` 中临时生成的
`\\sram_wrap` 两处接线错误**，不是同步 SRAM 宏本身不可做门级功能验证。

两处错误（均在两个 `\\sram.0.0` / `\\sram.0.1` 实例上）：

1. `sram_wrap.wdata` 把 4 个 32-bit 移位值拼进 32-bit 端口，实际只保留低 8 位；
   改为 `assign \\sram_wrap.wdata = build_soc_coursesimsoc_coursesimsoc_ram_bus_dat_w;`。
2. SRAM 宏读地址错误地取自已经寄存一拍的 `sram_adr0[9:0]`，比 RTL 多一拍读延迟；
   两个实例改为 `read_address(build_soc_coursesimsoc_coursesimsoc_ram_bus_adr[9:0])`，
   bank 选择继续使用 `sram_adr0[10]`。

第一次故障发生在 cycle 4150 附近，原因是栈 store/load 经截断的 SRAM 写数据损坏，
`ra` 返回地址被破坏；不是宏读流水线导致的不启动。

## 2. 修正后通用 mapped netlist 全量回放 PASS

修正网表 `/mnt/e/sram_routed_trace_replay/mapped5_fixed.v`（SHA-256
`e33c586fbeb3cf64d12db4596d0a0943efd5dff2376a81f5dd9e0dfc483e7e50`，
778,372 bytes），搭配 25 个 `banks-nanosw` combinational ROM bank 网表、
`sky130_clean_lib_baseline.v` 和零延迟同步 SRAM 行为模型 `sram_sync_model.v`，
在 `nanosw-boundary-ref-trace/port-trace.txt`（SHA-256
`0dfddf5f962e2b39cc57ed713a6b9088db0955f3f51c60a853a745d457b7e8cd`）上
逐周期回放：

| 项目 | 结果 |
|---|---:|
| checked cycles | **134,101,816 / 134,101,816** |
| mismatches | **0** |
| `STUDENT_CPU` records | **1000 / 1000** |
| record mismatches | **0** |
| Nano weather tokens | **11/11 exact**（`67,69,84,97,90,56,71,51,82,8,4`） |
| `cpu_complete` / `native_complete` | true / true |
| validation status | **PASS** |

证据已放入 `fullsoc/`：

- `fullsoc/mapped5_fixed_trace_1000.log`（SHA-256
  `0d563ff93a9aa863e55c99f32ca5347c5d41dde1548c3ac18f3dad83f0f563b3`）
- `fullsoc/mapped5_fixed_trace_run.log`（末行
  `DONE checked=134101816 mismatches=0 first=-1 cpu=1 native=1`）
- `fullsoc/mapped5_fixed_trace_mismatch.log`（0 bytes）
- `fullsoc/mapped5_fixed_replay_summary.json`（含所有输入/输出 SHA-256 与校验结果）

这是 **Yosys mapped 行为网表**（无 `sky130_fd_sc_hd` 标准单元实例、无 SRAM 硬宏）
的 mapping-level 诊断证据，`is_routed_gate=false`；它证明候选 CPU 的映射逻辑在修复
wrapper 后是功能正确的，但不是标准单元门级网表，也不能当作 routed gate 签核 PASS。

> 补充静态证明与 2x2 消融（两处缺陷各自单独修复仍在 cycle 4150 失配，二者同时修复才全量 0 mismatch）见 `measurements/phase2_root_cause_sram_mapping.md` / `.json` 与 `scripts/check_routed_sram_mapping.py`；原始 `fullsoc_6_final.v` 的 `din0[31:8]` 常量 0 与 `addr1` 来自 `sram_adr0` DFF 均已在布线网表上做机器检查。另：`mapped5_fixed.v` 是 Yosys 映射级行为网表，含 0 个 `sky130_fd_sc_hd` 单元，因此该 mapped 回放实际不依赖 clean cell library（该库用于原始 routed `fullsoc_6_final.v` 重放）。

## 3. 规范 10 ns routed top 与 routed gate 状态

- 规范候选 mapped top `build/top_final.v`（SHA-256
  `61fae7826ea8a187a77044acdb06fa795c14851279d8ad6025fdc05ecaeeb32a`）
  与基线规范 top（`physical/cpu/top/6_final.v.gz` 解压）逐字节一致，带正确的
  canonical 12-macro SRAM 接线（完整 32-bit `sram.0.0.storage.din0`、无
  `sram_adr0` 读地址错误）。
- ORFS `nanosw` 10 ns routed top `6_final.v`（SHA-256
  `e7853cb01295da04e15facc004bf34d1fdd579b207a893190618eb22541aea4a`）：
  `physical/top_physical_results.json` 为 PASS，setup **+0.290046 ns**、hold
  **+0.202292 ns**、Fmax **102.987 MHz**、DRC 0、antenna 0、面积 8,937,580 µm²、
  269,636 stdcells、12 macros、25 banks；GDS 400,973,334 bytes（SHA-256
  `e7606dce...`）。
- 当前 ORFS `nanosw` bank 目录（2026-12-12 重跑覆盖）是组合逻辑（0 flops、
  500x500）；它**不是** top 物理签核使用的 2026-12-10 300x300 registered
  candidate banks（bank abstracts 见 `physical/banks/`，clocked LIB）。规范 top
  的 `mini_rom_bank_q` 要求 bank 寄存输出；组合 bank 会导致数据/选择错拍而不能
  正常启动。详见 `candidate_bank_netlist_provenance.md`。candidate ROM 内容
  在 `banks-nanosw` / `banks-nanosw-registered` 中都与 `sim_rom.init` 前
  12,420 words 逐字一致（尾部零填充）。
- 规范 10 ns routed top 的 Verilator 门级回放构建正在独立目录
  `/mnt/e/sram_routed_trace_replay/obj_nanosw10` 运行（尚未完成）；在 1000 条
  日志完成前 routed gate 仍是 **HOLD**，不得写成 PASS。

## 4. 保留中的旧 routed 回放

- 旧 `boundary-10/6_final.v`（1 MHz）全量回放：PID 938，输出
  `fullsoc-trace-routed10/out-routed-full/`，上次观测 126M/134.1M cycles，
  `mismatches=0`。
- 旧 ECO 网表全量回放：PID 6841，输出 `/mnt/e/routed10_eco_replay/out-eco-full/`，
  上次观测 107M/134.1M cycles，`mismatches=0`。
- 两者均未触碰、未重启，仍作为旧 1 MHz 对象的中途证据；最终 100 MHz 签核对象是
  规范 `nanosw` 10 ns routed top（若 routed gate 回放通过）。
