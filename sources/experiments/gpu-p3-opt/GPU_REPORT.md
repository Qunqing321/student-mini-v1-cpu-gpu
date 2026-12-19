# GPU P3 MoE Optimization and Re-Sign-off Report

Workspace: `D:\student-mini-v1-gpu-resign` (isolated; the protected package
`D:\student-mini-v1-cpu-gpu` and build tree `D:\student-mini-v1-cpu-gpu-build`
were not modified).  This report covers the GPU part of the personal grading
checklist (`清单-个人-设计与分析.md`) and the software-only P3 candidate
`GPU-P3-A1-fast-rne-route-zero`.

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
    24 个绑定输入 SHA-256 校验通过。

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
### 未完成 / HOLD（如实披露）

- 无未完成项：官方 latency-2 视图的 full `1000×2` gate-level replay、full `12/12` Nano gate-level replay、top-level/glue 与 full-chip total power 均已实测完成；先前 HOLD 全部关闭。
- 披露：完整 `1000×2` latency-2 重放使用经 `33/33` 参考引擎样本逐字段验证的紧凑引擎 `gatesim_fast2`（SHA-256 `b50d91e17ae3f8b195727ed9c7f44443f98afaf39d9fb929c65d4d8a4092951f`）；Nano 重放使用修正同沿 macro read/write 冲突顺序（read-before-write，与 Verilator OpenRAM 模型一致）的 `gatesim_fast3`（SHA-256 `fdb31cb6b50d927e12b8a71e26cdddadbcbdac1b8275be3c6dfe0c8108b8c167`，同样经 `33/33` 参考引擎样本逐字段验证）。两个引擎均省略 SAIF/toggle 计数；`gatesim_fast3` 的调度修正仅影响同 macro 同地址同沿冲突的 read 返回值，官方 latency-2 样本/完整输出不受影响，而 Nano 完整 trace 需要该修正。power 仅对 30 candidate workloads 与 3 个 seed-01 配对 workload 测量（block + top-level/glue 层次划分），不覆盖 1000 条 workload 的功耗；OpenRAM SRAM `internal_power` 因库模型无效被剔除，仅保留 macro leakage 与引脚电容。旧 Dec-15 latency-3 / 旧物理视图结果仅保留为历史诊断记录。所有证据副本位于 `work/optimization/official_latency2_evidence/`；`work/optimization/evidence.json` 与 `work/optimization/gate_power_evidence.json` 已写入更新后的 `official_latency2_resignoff`。

## 0. 历史状态（2026-12-15 旧 latency-3 / 旧物理视图，已被上方 2026-12-19 官方 latency-2 结果取代）

| item | status | evidence |
|---|---|---|
| Baseline GPU physical implementation (q0/q1/q2/q3/top) | Blocks q0..q3 **PASS** (final views); top physical netlist/Odb/DEF/SPEF has a **documented defect**: all 13,498 `top_port_buf` cells were eliminated (`.Y` vs `.X` pin) | `work/runs/top-fullchip-sta-signoff.completion.json`, `SIGNOFF.md`, section 3.5, `work/optimization/GATE_REPLAY_ROOT_CAUSE.md` |
| Full-chip 10 ns STA setup / hold | **PASS (recorded on final views; top port buffers absent)**: +0.048 ns / TNS 0; +0.022 ns / TNS 0 | `work/runs/top-fullchip-sta-signoff.{rpt,completion.json}`, section 3.5 |
| Gate-level replay on final routed blocks + pin-corrected logical top | **PASS samples**: 8/8 exact baseline+candidate on ordinals 0/330/660/710, plus **30/30 exact candidate** on the 30 packaged power workloads; 0 mismatched cycles, 0 races, against rebuilt icache-latency-3 boundary | section 3.5; `work/optimization/gate_power_evidence.json`, `gate_lat3_replay/`, `gate_lat3_power30/` |
| Baseline final-view power | **COMPLETE** 30/30 workloads; 1179.81 mW avg vs 1263.79 mW original (-6.64%) | `work/power-30/{records.json,completion.json}` |
| Protocol MINI-31/32/33 (baseline RTL, 3 counter classes) | **PASS**: 90/90 | `inputs/sources/build/student-mini/gpu-protocol-results/.../completion.json` |
| GPU Nano SimX, baseline vs candidate, 12 frozen questions | **PASS**: 12/12 exact token/state; geo cycles **1.3948x (+39.48%)** | `work/optimization/nano_simx_summary.json`, `nano_simx_{baseline,candidate}/` |
| GPU Nano RTL, baseline vs candidate, 12 frozen questions | **PASS exact**: 12/12 tokens and full token-state hashes; geo cycles **1.39682x (+39.68%)**; total cycles 132,751,799 -> 95,244,669 | `work/optimization/nano_rtl_summary.json`, `nano_rtl_{baseline,candidate}/` |
| GPU Nano RTL q00 timing split (P3 primary) | **PASS exact**; full-session **1.4031x (+40.31%)**; first token **1.5068x (+50.68%)**; per-token **1.3090x (+30.90%)** | `work/optimization/nano_rtl_q00_summary.json`, `nano_timing/*_q00_rtl.log` |
| Candidate vs local rebuilt baseline RTL, all 1000 records | **PASS 1000/1000 exact both**; geo cycles **1.25741x (+25.74%)** overall (P1 +2.51%, P2 +4.69%, P3 +86.27%); 0 regressions >5% | `work/optimization/board_candidate_p3fast/`, `board_baseline/`, `summary_full/` |
| Post-route netlist correctness (pre/post, 1000 records) | **HOLD** for full 1000x2; exact gate replay samples: 8/8 baseline+candidate (4 workloads) + 30/30 candidate (30 packaged power workloads) | section 3.5; see `SIGNOFF.md` gate-replay blocker |
| Gate-level Nano token replay | **HOLD** | gate-level Nano harness/replay not run; RTL 12/12 exact and SimX 12/12 exact are supporting only |
| Candidate gate-level activity/power/SAIF | **PASS measured q0..q3 on 30 workloads** (100% pin annotation); top-level excluded due missing top-port buffers | section 3.5; `work/optimization/gate_power_evidence.json`, `candidate_power_30/` |

The candidate is **software-only** (device kernel source, no RTL/netlist
change).  Therefore the final physical netlist, DEF, SPEF and SDC are
unchanged and the baseline physical/timing sign-off remains applicable; no
new hardware timing closure claim is made for the software change.

## 1. Compliance, numeric contract and version binding (A1, A4)

### 1.1 Numeric contract and exactness of the optimizations

The GPU implementation follows the frozen contract: INT8 inputs, INT32 dot
products, Q5.11 scaled scores/activations (`course_int32_scale_to_q5_11`),
Q1.15 exponential LUT results (`course_exp_neg_q15`), Q5.11/Q1.15 SiLU LUT
(`course_silu_q11`), Q22 -> INT8 RNE with saturation
(`course_q22_requantize_int8`), and BF16 RNE output
(`course_gpu_bf16_rne_bits`).  K is limited to 1..4 for P1, rows to 1..2,
splits to {1,2,4}; P1/P2/P3 return the status codes required by the
descriptor, and bus-fault injection is performed by the platform adapter, not
by the kernel.

The two submitted device changes preserve every bit:

1. **`COURSE_PROMOTION_GPU_FAST_RNE=1`** replaces the runtime denominator
   shift-count loop in the power-of-two branch of `gpu_round_even_u64`.
   - In `course_gpu_int32_scale_to_q5_11`, when `shift >= 0`, `scaled =
     product << shift`; when `shift < 0`, with `n = -shift`, quotient
     `product >> n`, remainder `product & (2^n-1)`, half `2^(n-1)`, and
     increment on `remainder > half || (remainder == half && (quotient & 1))`.
   - In `course_gpu_q22_requantize_int8`, the power-of-two significand
     `significand == 0x800000` uses direct RNE division by `2^23`
     (`quotient = numerator >> 23`, remainder mask `2^23-1`, half `2^22`).
     For all other significands, the generic quotient/remainder division and
     RNE rule is retained.
   These are algebraic identities of the original RNE operations; they remove
   the software loop that counted shift bits at run time.
2. **`COURSE_PROMOTION_P3_ROUTE_ZERO=1`** adds an early exit in P3 when
   `route == 0.0f`: it emits exactly 16 zero BF16 words for the row and
   increments the output count exactly as before, without computing gate, up,
   SiLU or down.  Since the final P3 BF16 calculation multiplies by
   `route == 0.0f` and the original code already had `route==0.0f ? 0 : ...`,
   the output is bit-identical.

The host functional verifier (`scripts/host_verify_candidate.py`) checked all
1000 records bit-for-bit for baseline and candidate (`work/optimization/
host_verify_base.log`, `host_verify_p3fast.log`: 1000/1000 pass), and the full
RTL boards below independently verify all 1000 pre-optimization and
post-optimization RTL records.  Host verification is supporting evidence only;
the RTL replay is the authoritative functional/performance evidence here.

### 1.2 Versions and bindings (A1.4)

| item | value / path |
|---|---|
| locked ORFS / OpenROAD / OpenSTA / Yosys | ORFS `aabf2a39`, OpenROAD 26Q2, OpenSTA 3.1.0, Yosys 0.71 (see `SIGNOFF.md`, `STATUS.md`) |
| PDK / corner | sky130HD, `sky130_fd_sc_hd__tt_025C_1v80` (tt, 25 C, 1.8 V) |
| source package (read-only) | `D:\student-mini-v1-cpu-gpu` |
| candidate source | `candidate/gpu-p3/student_mini.cu`, `candidate/gpu-p3/platform_full.cu`, `candidate/gpu-p3/student_mini_native_nano.c` |
| candidate defines | `COURSE_PROMOTION_GPU_FAST_RNE=1`, `COURSE_PROMOTION_P3_ROUTE_ZERO=1` |
| candidate device fatbin SHA-256 | `6340f02944c7a7a06e0b9fe48cafbd42cceddca27a6d5babef2ea3d6757b9d5b` (matched `p3_fast` and `final_candidate`) |
| frozen input image | `work/optimization/inputs.bin` (1000 records, 1,936 bytes each, 1,936,000 bytes) |
| golden records | `D:\student-mini-v1-cpu-gpu\data\records\gpu.jsonl` (1,000 records with input SHA-256, seed, golden bits) |
| all measured file hashes | `work/optimization/evidence.json` (`files` map) |

### 1.3 Reproducibility commands (A4)

The optimization board is reproducible from the isolated tree with
`scripts/reproduce_gpu_optimization.sh verify` (recomputes all summaries and
checks from existing evidence) or `scripts/reproduce_gpu_optimization.sh full`
(rebuilds variants and reruns boards; slow).  The individual steps are:

```bash
python3 scripts/host_verify_candidate.py  # optional fast host bit-exact check
python3 scripts/run_gpu_board.py work/optimization/build/baseline \
  --out work/optimization/board_baseline --workers 8
python3 scripts/run_gpu_board.py work/optimization/build/p3_fast \
  --out work/optimization/board_candidate_p3fast --workers 8
python3 scripts/summarize_gpu_optimization.py \
  --baseline work/optimization/board_baseline \
  --candidate work/optimization/board_candidate_p3fast \
  --out work/optimization/summary_full
python3 scripts/summarize_nano.py \
  --baseline work/optimization/nano_simx_baseline \
  --candidate work/optimization/nano_simx_candidate \
  --out work/optimization/nano_simx_summary.json
python3 scripts/summarize_nano_rtl.py \
  --baseline work/optimization/nano_timing/baseline_q00_rtl.log \
  --candidate work/optimization/nano_timing/candidate_q00_rtl.log \
  --out work/optimization/nano_rtl_q00_summary.json
```

Every per-record record JSON stores the ordinal, input SHA-256 (joined from the
frozen golden record file), counter class, status/output bits/selected/primitive,
instructions, cycles, raw log SHA-256 and gzip log SHA-256; Nano frozen input
image/manifest hashes and expected session identities are additionally recorded
in `work/optimization/nano_inputs.json`.  Raw logs are in
`work/optimization/board_*/logs/`; summary CSV/JSONL are in
`work/optimization/summary_full/`.  Nano records store binary SHA-256, log
SHA-256 and token-state SHA-256.

## 2. Correctness: RTL and Nano evidence (A2, A3)

### 2.1 RTL boards (pre- and post-optimization RTL)

The two boards use the same pinned RTL simulator/runtime build, same frozen
`inputs.bin`, one case per process (one launch), counter class 0 and
`VORTEX_PROFILING=0`.  Both boards compare status, output bits, selected token
IDs and primitive value against `data/records/gpu.jsonl`.

- Baseline rebuilt RTL (`work/optimization/board_baseline/records/*.json`):
  **1000/1000 complete** with exact golden output/status/selection/primitive
  (see `summary_full/summary.json`).
- Optimized RTL (`work/optimization/board_candidate_p3fast/records/*.json`):
  **1000/1000 complete** with exact golden output/status/selection/primitive.
  A first run had five transient simulator process failures (`exit -11`, no
  result record) at ordinals 19, 276, 453, 613, 736; those five cases were
  rerun with the same binary/command and all five passed (records verified).
- The baseline first full run had four transient simulator process failures
  (`exit -11`, no result) at ordinals 123, 410, 476, 742; those four were
  removed and rerun with the same binary/command and all four passed, leaving
  1000/1000 complete baseline records.
- The protocol cases MINI-31/32/33 are included in the 1000-record boards and
  pass in both classes (class 0 here; baseline multi-class protocol evidence is
  90/90 in `SIGNOFF.md`).

**Four-place requirement (A2):**

| place | status | measured result |
|---|---|---|
| pre-optimization RTL | **PASS** | 1000/1000 bit-exact (local rebuilt baseline board) |
| pre-optimization routed netlist | **HOLD** | no complete 1000-record final-netlist replay; `gatesim`/gate replay blocker documented in `SIGNOFF.md` |
| post-optimization RTL | **PASS** | 1000/1000 bit-exact (candidate board) |
| post-optimization routed netlist | **HOLD** | hardware unchanged; full netlist replay not completed |

The candidate is device software only; the final routed netlist is identical
to the baseline netlist (`work/orfs/results/.../6_final.v`, SHA-256 values in
`work/runs/top-fullchip-sta-signoff.completion.json`).  A partial gate replay
on representative cases is not substituted for the missing full 1000-record
netlist evidence; A2's four-place coefficient is therefore reported honestly
as incomplete.

### 2.2 NanoChat (A3, D4)

Twelve frozen image inputs were executed on the GPU target in SimX for
baseline and candidate; each record was joined to the validation-selected PTQ
reference (`work/nano-gpu-summary.json`).  All 12 candidate sessions match
baseline exactly in token sequence, full hidden/logit BF16 lines and
completion counters (`token_state_sha256`), and all 12 match the frozen
expected tokens.

| question (index) | tokens | baseline cycles | candidate cycles | cycle speedup |
|---|---:|---:|---:|---:|
| 0 你好呀 | 4 | 6,688,203 | 4,754,696 | 1.4067 |
| 1 早上好 | 4 | 6,676,171 | 4,741,846 | 1.4079 |
| 2 嗨 | 4 | 5,371,339 | 3,900,141 | 1.3772 |
| 3 你叫什么 | 7 | 10,562,333 | 7,637,350 | 1.3830 |
| 4 你是谁呀 | 7 | 10,554,726 | 7,631,474 | 1.3831 |
| 5 介绍自己 | 7 | 10,558,760 | 7,635,353 | 1.3829 |
| 6 今天天气怎么样？ | 11 | 18,505,314 | 13,381,375 | 1.3829 |
| 7 今天会下雨吗？ | 11 | 17,630,139 | 12,791,002 | 1.3783 |
| 8 现在冷不冷？ | 11 | 16,813,588 | 12,246,983 | 1.3729 |
| 9 一加一等于几？ | 5 | 10,471,553 | 7,320,837 | 1.4304 |
| 10 1+1是多少？ | 5 | 10,492,169 | 7,336,677 | 1.4301 |
| 11 一加一？ | 5 | 8,387,011 | 5,973,303 | 1.4041 |

SimX geometric-mean cycle ratio **1.394814x (+39.48%)**; total instruction
ratio **1.402951x (+40.30%)**; all 12 exact.  SimX is used here only for the
12-question functional/context comparison; the checklist's authoritative
RTL-cycle measurement is the full RTL run below.

**Full 12-question Nano RTL comparison.**  The same frozen image inputs were
run with both baseline and candidate native_nano binaries on the pinned GPU
RTL simulator (`work/optimization/nano_rtl_baseline/`,
`nano_rtl_candidate/`; summary `work/optimization/nano_rtl_summary.json`).
All **12/12** pairs are complete with exact token sequences, exact complete
lines and identical full `token_state_sha256` (hidden/logit BF16 lines and
tokens); candidate RTL records also match the 12 SimX baseline state hashes.

| q | question | tokens | RTL baseline cycles | RTL candidate cycles | cycle speedup | exact |
|---:|---|---:|---:|---:|---:|---|
| 0 | 你好呀 | 4 | 6,695,349 | 4,753,114 | 1.4086 | yes |
| 1 | 早上好 | 4 | 6,683,504 | 4,740,491 | 1.4099 | yes |
| 2 | 嗨 | 4 | 5,376,194 | 3,897,788 | 1.3793 | yes |
| 3 | 你叫什么 | 7 | 10,567,226 | 7,628,865 | 1.3852 | yes |
| 4 | 你是谁呀 | 7 | 10,559,509 | 7,622,859 | 1.3852 | yes |
| 5 | 介绍自己 | 7 | 10,563,698 | 7,626,833 | 1.3851 | yes |
| 6 | 今天天气怎么样？ | 11 | 18,498,989 | 13,358,295 | 1.3848 | yes |
| 7 | 今天会下雨吗？ | 11 | 17,623,368 | 12,770,531 | 1.3800 | yes |
| 8 | 现在冷不冷？ | 11 | 16,806,831 | 12,226,274 | 1.3746 | yes |
| 9 | 一加一等于几？ | 5 | 10,481,000 | 7,317,501 | 1.4323 | yes |
| 10 | 1+1是多少？ | 5 | 10,501,400 | 7,333,148 | 1.4320 | yes |
| 11 | 一加一？ | 5 | 8,394,731 | 5,968,970 | 1.4064 | yes |

RTL all-12 geometric-mean cycle speedup **1.396825x (+39.68%)**; total
cycles 132,751,799 -> 95,244,669 (1.39380x); instruction speedup
**1.402951x (+40.30%)** (13,302,241 -> 9,499,984).  All 12 RTL records
match the SimX token/state identity and are exact; the small RTL/SimX cycle
difference is simulator model context, so RTL values above are the
authoritative checklist cycles.

**Representative RTL q00 timing split (你好呀, 4 generated tokens, P1=1,
P2=3, P3=18).**
Both binaries are the same generated Nano kernel with observation-only
`mcycle` (CSR 0xB00) reads at kernel start, at each token store and at kernel
end; tokens equal the uninstrumented frozen session and the two instrumented
runs have identical `token_state_sha256`
`9f09f7b7c623629536085b3cd47ce6d306ead860a2f0931cd1977b75a7ca05ac`.

| metric (RTL cycles) | baseline | candidate | speedup | gain |
|---|---:|---:|---:|---:|
| full session PERF cycles (incl. 105,789 / 105,365 startup) | 6,671,159 | 4,754,659 | 1.4031 | 40.31% |
| kernel cycles (mcycle end-start) | 6,564,993 | 4,649,060 | 1.4121 | 41.21% |
| first-token latency (step 0 - kernel start) | 3,652,275 | 2,423,879 | 1.5068 | 50.68% |
| mean inter-token decode (steps 1-3 intervals) | 970,739.3 | 741,613.7 | 1.3090 | 30.90% |
| instructions | 670,027 | 475,703 | 1.4085 | 40.85% |

Token traces: baseline and candidate both `23, 52, 109, 4`; complete line both
`STUDENT_NATIVE_GPU_COMPLETE count=4 p1=1 p2=3 p3=18`.  The RTL files are
`work/optimization/nano_timing/{baseline,candidate}_q00_rtl.log` and the JSON
summary is `work/optimization/nano_rtl_q00_summary.json`.  Instrumentation
adds only the timestamp fields/CSR reads and changes layout slightly: in SimX
it gives baseline 6,665,433 cycles / 670,027 instr and candidate 4,756,333 /
475,703 vs the uninstrumented table above 6,688,203 / 672,329 and 4,754,696 /
475,463; both RTL runs use the identical instrumentation, so the RTL ratio is
matched, while the 12-question table above remains the uninstrumented SimX
reference.  Instrumentation overhead is disclosed rather than hidden; the
first-token/per-token split is available only with the timestamped build.

For A3's open-question / honesty / explanation checks: the 1-layer, 1,344-
parameter INT8 PTQ NanoChat model was trained on CPU seed 1 and its 256-token
vocabulary/context-32 architecture has no factual knowledge base; the frozen
questions exercise greeting/identity/weather-fallback/arithmetic patterns
(meta: 1 layer, hidden 16, heads 1, experts 2+1 shared, vocab 256, context 32,
max generated tokens 12; see `SPEC.json` and `work/nano-gpu-summary.json`).
Its responses are token patterns learned from the training distribution, not
retrieved facts; the 12 frozen token streams and logits are preserved in the
Nano records.  Full 12-question RTL execution is exact (12/12 tokens and full
BF16 state); gate-level Nano token replay is **HOLD** with the gate replay
blocker, so A3.5 is not claimed as PASS until post-route netlist Nano replay
reproduces the tokens.

## 3. Physical, timing and power hand calculations (B1, B3)

### 3.1 Critical path and logical-effort check (B1.1)

The sign-off STA critical path starts at the q1 dcache SRAM macro output
`u_macro/dout1[27]` (falling-edge launch) and ends at
`core_rsp_queue...stream_buffer.g_buffer.data_out_r[28]$_DFFE_PP_/D`.
The data-path portion after the macro has 21 standard-cell stages and
**4.596 ns** of STA incremental delay.  Using the final q1 Liberty input-pin
capacitances, q1 SPEF wire capacitances, Verilog fanout and sink pin
capacitances, each stage's effective electrical effort
`h = C_out/C_in` was calculated; textbook logical-effort `g` and parasitic
`p` values were applied with `tau = 0.017 ns` (sky130 HD `inv_1` Liberty at
the FO4 load 4*0.002302 pF = 0.00921 pF and ~0.023 ns input slew gives
~0.08 ns, and FO4 = tau*(p+g*4) = 5*tau, so tau ~0.016-0.017 ns):
`t_est = tau * (p + g*h)`.

| stage | cell | C_out (pF) | C_in (pF) | h | g / p | STA delay (ns) | hand t_est (ns) |
|---:|---|---:|---:|---:|---:|---:|---:|
| 0 | `wire39627` buf_2 | 0.11999 | 0.001727 | 69.48 | 1 / 2 | 0.302 | 1.215 |
| 1 | `wire39626` buf_6 | 0.02977 | 0.00462 | 6.44 | 1 / 2 | 0.307 | 0.144 |
| 2 | `wire39625` buf_6 | 0.01738 | 0.00462 | 3.76 | 1 / 2 | 0.126 | 0.098 |
| 3 | `wire39624` buf_6 | 0.00540 | 0.00462 | 1.17 | 1 / 2 | 0.105 | 0.054 |
| 4 | `wire39623` buf_6 | 0.02062 | 0.00462 | 4.46 | 1 / 2 | 0.116 | 0.110 |
| 5 | `wire38233` buf_6 | 0.01327 | 0.00462 | 2.87 | 1 / 2 | 0.114 | 0.083 |
| 6 | `wire38232` buf_12 | 0.10883 | 0.009187 | 11.85 | 1 / 2 | 0.137 | 0.235 |
| 7 | `wire38231` buf_16 | 0.10181 | 0.013639 | 7.46 | 1 / 2 | 0.237 | 0.161 |
| 8 | `wire38230` buf_16 | 0.03440 | 0.013639 | 2.52 | 1 / 2 | 0.213 | 0.077 |
| 9 | `wire38229` buf_16 | 0.04029 | 0.013639 | 2.95 | 1 / 2 | 0.136 | 0.084 |
| 10 | `place35224` buf_16 | 0.21712 | 0.013639 | 15.92 | 1 / 2 | 0.154 | 0.305 |
| 11 | `_375271_` mux2i_4 | 0.00896 | 0.008266 | 1.08 | 2 / 3 | 0.430 | 0.088 |
| 12 | `_375272_` nor2_4 | 0.03295 | 0.008687 | 3.79 | 5/3 / 2 | 0.090 | 0.141 |
| 13 | `_375273_` and2_4 | 0.01113 | 0.002424 | 4.59 | 4/3 / 3 | 0.202 | 0.155 |
| 14 | `place32205` buf_12 | 0.19156 | 0.009187 | 20.85 | 1 / 2 | 0.142 | 0.388 |
| 15 | `_271374_` mux4_2 | 0.01220 | 0.001789 | 6.82 | 3 / 5 | 0.701 | 0.433 |
| 16 | `place31820` buf_12 | 0.09330 | 0.009187 | 10.16 | 1 / 2 | 0.186 | 0.207 |
| 17 | `_271377_` a211oi_4 | 0.01403 | 0.009125 | 1.54 | 2 / 3 | 0.308 | 0.103 |
| 18 | `place31396` buf_12 | 0.14287 | 0.009187 | 15.55 | 1 / 2 | 0.239 | 0.298 |
| 19 | `_271378_` a21oi_4 | 0.01394 | 0.008596 | 1.62 | 5/3 / 2 | 0.081 | 0.080 |
| 20 | `_277820_` mux2_4 | 0.00475 | 0.002280 | 2.08 | 2 / 3 | 0.270 | 0.122 |

Total STA data-path delay **4.596 ns** versus hand logical-effort estimate
**4.581 ns** (-0.015 ns, -0.3% total).  Per-stage errors are larger and
partially cancel: stage 0 (`buf_2`) drives a 0.116 pF wire with a low input
capacitance, so the lumped logical effort `h=69` overestimates the actual
drive-strength-normalized delay (1.215 vs 0.302 ns), while stage 11
(`mux2i_4`, 0.088 vs 0.430 ns) and stage 15 (`mux4_2`, 0.433 vs 0.701 ns)
have large intrinsic/select-path delay and slow input slews (q1
`report_checks -fields` shows slews up to 0.25 ns), which a logic-effort
formula without slew cannot model.  The per-stage load data and exact script
are `work/optimization/handcalc.json` and `scripts/gpu_handcalc.py`; the
detailed q1 field report is `work/optimization/q1_endpoint_fields.rpt` (whose
per-stage cap values agree with the hand table to ~0.1%).

### 3.2 Long-wire Elmore check (B1.2)

For the q1 critical macro output net `macro_rdata[27]` (SPEF token `*51188`,
total extracted capacitance **0.0829164 pF**), the SPEF RC tree was reduced
along the critical path `macro/dout1[27] -> wire39627/A`.  The 10 series
resistors sum to 554.79 ohm; the hand Elmore formula
`T_E = sum_i R_i * C_downstream(i)` (assigning coupling capacitors to the path
nodes they touch, half to each path node for path-to-path coupling) gives
**25.85 ps**.

OpenSTA on the same q1 routed netlist + SPEF (`scripts/q1_delay_probe.tcl`,
`work/optimization/q1_delay_probe.log`, q1 block `report_arrival`) gives
falling arrival 8.202682 ns at `u_macro/dout1[27]` and 8.229443 ns at
`wire39627/A`: extracted net delay **26.761 ps**.  Difference: -0.915 ps
(-3.42%).  The small underestimate is expected because Elmore is a
first-moment estimate and the SPEF network has distributed coupling and
multiple non-path branches; the exact path terms are in
`work/optimization/elmore_macro_rdata27.json`.

### 3.3 Power hand calculation and SAIF toggle rate (B1.3, B1.4)

The condition is tt 25 C, 1.8 V, 10 ns clock (`f = 100 MHz`).  Summing the
`--match clk` SPEF capacitance on the five final physical views gives:

| view | clock wire cap (pF) |
|---|---:|
| top | 0.9846 |
| q0_LL | 129.0354 |
| q1_LR | 72.7754 |
| q2_UL | 100.7460 |
| q3_UR | 46.9973 |
| **total** | **350.5387** |

The SAIF trace (`work/power-30/p1-seed01/q0_LL/window.saif.gz`) runs for
1,080,030,000 ps = 108,003 clock cycles at 10 ns; the top-level `clk_i` net
has `TC = 216,006` transitions = 108,003 rising edges, so the switching
activity for the αCV²f formula is `α = 108,003/108,003 = 1.0` rising
transition per cycle.  Hand wire-only clock switching power is:

`P_wire = α C V² f = 1.0 * 350.5387 pF * (1.8 V)² * 100 MHz = 113.575 mW`.

The OpenROAD power reports for `p1-seed01` on the final views give Clock
switching **258.708 mW**, Clock internal **340.880 mW**, Clock total
**599.588 mW**, and total chip **1179.775 mW**.  The switching-only effective
load is `C_eff = 258.708 mW / ((1.8 V)² * 100 MHz) = 798.48 pF`; the
difference 447.94 pF is cell input-pin/output capacitance and internal
switching not present in the SPEF wire-cap sum.  The 2.28x ratio between
OpenROAD Clock switching and wire-only hand power, and the 340.88 mW Clock
internal component (short-circuit/inside-cell power, not captured by αCV²f),
quantify the hand-model deviation.  Over all 30 workloads (`work/power-30/
records.json`) the final-view power is 1179.81 mW average versus 1263.79 mW
for the comparable packaged baseline (-6.64% physical reimplementation
difference, not the optimization delta).  The baseline hand calculation above
uses the packaged `p1-seed01` SAIF; the rebuilt latency-3 gate-replay baseline
on the same final block views reproduces the packaged baseline block sum within
0.05% (section 3.5), validating the activity/power pipeline.  Candidate block
power is now measured for q0..q3 blocks on all 30 packaged power workloads in
section 3.5 (mean block power nearly unchanged, weighted block energy
-24.81%); top-level power remains unmeasured because the final top physical
netlist lost all top-port buffers.

### 3.4 Timing equations, conditions and correctness standard (B3)

Setup check on the sign-off critical path (`work/runs/
top-fullchip-sta-signoff.rpt`):

- Launch: falling core clock edge at 5.000 ns + propagated launch clock
  insertion to macro clk1 3.918 ns = 8.918 ns; macro clk1->dout1 0.745 ns;
  data logic+wire 4.594 ns => **data arrival 14.257 ns**.
- Capture: next rising core clock edge 10.000 ns + propagated capture clock
  insertion 4.541 ns = 14.541 ns; library setup time 0.235 ns => **required
  14.306 ns**.
- **Setup slack = 14.306 - 14.257 = +0.048 ns (MET)**; TNS = 0.

Hold check (worst min path q2 icache `read_live_q` -> `held_data_q[31]`):
data arrival 5.584 ns; capture clock arrival 5.603 ns minus library hold time
0.040 ns => required 5.563 ns; **hold slack = 5.584 - 5.563 = +0.022 ns
(MET)**, TNS = 0.  All paths are timed through the final top + four block
netlists with final SPEFs, propagated clocks, tt 25 C 1.8 V sky130HD, 10 ns
period and the restored virtual IO clock latency in
`work/runs/top-fullchip-sta-fixed.sdc`.

Correctness standard: `data/records/gpu.jsonl` golden records (derived from
the frozen RTL oracle/golden vectors) are the reference; each measured record
is compared bit-for-bit on all output BF16 words, status, selected token IDs
and primitive value, plus full Nano token/hidden/logit lines and SHA-256 state
hashes.  Any bit mismatch would fail the record; all 1000 candidate and
baseline RTL records matched exactly.

### 3.5 Gate-level replay root cause, latency-3 reconstruction and candidate block power (B1.3, B1.4, D5)

Two independent physical-build discrepancies were found while recovering
post-route gate replay and candidate SAIF activity.  Full details and raw paths:
`work/optimization/GATE_REPLAY_ROOT_CAUSE.md` and
`work/optimization/gate_power_evidence.json`.

1. **Top-level `top_port_buf` cells were eliminated by a pin-name bug.**
   `buffer_top_ports.py` emitted `sky130_fd_sc_hd__buf_2` cells with pin `.Y`,
   but the sky130HD liberty pin is `.X`.  Synthesis log
   `work/orfs/logs/sky130hd/vortex_physical_top/student-mini-gpu-final-43082aff9f3673b6/1_synth.log`
   contains the 1000-message-capped `STA-0201 ... port Y not found` warnings and
   then `Removed 13499 unused instances and 6687 unused nets`.  Logical
   `1_2_yosys.v` has 13,498 `top_port_buf` cells with `.Y`; the corrected
   `work/gate-netlist/1_2_yosys.fixed.v` rewires all 13,498 to `.X`.  The final
   routed top `6_final.v` has **0** `top_port_buf` and **0** `buf_2` cells; its
   ODB/DEF/SPEF never routed those buffers/nets.  A pin-corrected logical top
   plus the final routed blocks compiles to a gatesim program with
   `nets=712430, elements=583399, flops=126183, macros=37, undriven_nets=0`
   (`work/optimization/gate_power_fixed2/program/summary.json`); the broken
   final top program has 6,773 undriven nets.
2. **Physical q2 icache contains a latency-3 pipeline stage, while the official
   mapped boundary is latency-2.**  Official
   `inputs/sources/build/student-mini/gpu-macro-boundary/44d8dbca.../project-banked.v`
   has `_param_ABA75_LATENCY = 2`; in `VX_cache_bank`,
   `localparam PIPE_EX = LATENCY - 2`, so latency 3 selects the extra
   `g_bubble_occ`/`reg_cmt` stage.  Final q2 netlist has 7 occurrences of
   `bank.g_bubble_occ.commit_valid` and 5 of `bank.g_fill_inflight.fill_busy`;
   q0/q1/q3 have 0 of both.  Pre-route `work/blocks/q2_UL/block.v` also has
   7/5 and pre-route gatesim has the same first mismatch at cycle 78, so this
   is an elaboration/source discrepancy, not routing/ECO damage.  A rebuilt
   boundary copy `work/optimization/gpu-macro-boundary-lat3/project-banked.v`
   changes only the single byte of that localparam (`2 -> 3`).

Rebuilding the activity RTL with only that latency-3 boundary gives baseline
cycles and output bits equal to the frozen golden records on four
representative workloads, and baseline trace-window durations equal the
packaged power-30 `p1/p2/p3-seed01` SAIF durations (108,003 / 115,990 / 215,091
cycles).  Replaying the latency-3 traces on the fixed logical top + final
routed q0..q3 blocks is bit-exact for baseline and candidate (0 mismatches,
0 races):

| ordinal | workload | base cycles | cand cycles | outputs exact (base/cand) | base replay checked / mismatch / races | cand replay checked / mismatch / races |
|---:|---|---:|---:|---|---|---|
| 0 | P1-MINI-01 seed 1 | 104,582 | 102,638 | yes/yes | 108,003 / 0 / 0 | 106,066 / 0 / 0 |
| 330 | P2-MINI-01 seed 1 | 112,569 | 110,646 | yes/yes | 115,990 / 0 / 0 | 114,074 / 0 / 0 |
| 660 | P3-MINI-01 seed 1 | 211,720 | 106,565 | yes/yes | 215,091 / 0 / 0 | 109,928 / 0 / 0 |
| 710 | P3-MINI-06 seed 1 | 368,795 | 30,028 | yes/yes | 372,166 / 0 / 0 | 33,370 / 0 / 0 |

Block-level power was measured by extracting the four block SAIF scopes from
each full-chip gatesim replay and annotating them on the final routed
q0/q1/q2/q3 ODB/SDC/SPEF with OpenROAD `report_power` (sky130HD, tt 25 C,
1.8 V, 10 ns; macro internal power excluded as in `work/power-30`).  Every
block/workload has **100.0% pin annotation** (0 unannotated pins):

| ordinal | base block power (mW) | cand block power (mW) | power delta | base energy (mJ) | cand energy (mJ) | energy delta |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 1178.214 | 1178.157 | -0.005% | 1.272507 | 1.249624 | -1.798% |
| 330 | 1178.424 | 1178.300 | -0.010% | 1.366854 | 1.344134 | -1.662% |
| 660 | 1178.388 | 1179.615 | +0.104% | 2.534606 | 1.296727 | -48.839% |
| 710 | 1178.223 | 1176.183 | -0.173% | 4.384945 | 0.392492 | -91.049% |

Four-workload mean block power is 1178.312 -> 1178.064 mW (-0.021%);
total block energy over the four windows is 9.558912 -> 4.282979 mJ
(-55.194%).  Average power is nearly unchanged (one P3 window is +0.104%)
while total energy falls with the shorter execution window.  As a methodology
check, the rebuilt baseline gate-replay block sums match the packaged baseline
`work/power-30` block sums within 0.043% on the three matching seed-01
workloads (p1-seed01 1178.725 -> 1178.214 mW, -0.043%; p2-seed01 1178.918 ->
1178.424, -0.042%; p3-seed01 1178.640 -> 1178.388, -0.021%).

**30-workload candidate block power.**  The candidate was then replayed on
all 30 packaged power workloads (ordinals 0..9, 330..339, 660..669 =
P1/P2/P3-MINI-01 seeds 1..10).  All 30 candidate gate replays are exact
(outputs match golden, 0 mismatched cycles, 0 races; min block annotation
100.0%, max unannotated pins 0).  Baseline comparison uses the packaged
final-view block values in `work/power-30/records.json` and packaged SAIF
durations (q0..q3 only; top excluded; seed-01 validation above agrees within
0.043%).  Grouped results (`work/optimization/candidate_power_30/summary.json`):

| group (10 seeds each) | base/cand cycles | cycle ratio | base/cand block power (mW) | power delta | base/cand energy (mJ) | energy delta |
|---|---:|---:|---|---:|---|---:|
| P1-MINI-01 | 1,095,791 / 1,076,351 | 1.0181x | 1178.805 / 1178.212 | -0.050% | 13.320521 / 13.085600 | -1.764% |
| P2-MINI-01 | 1,083,063 / 1,063,833 | 1.0181x | 1178.805 / 1178.201 | -0.051% | 13.170514 / 12.938017 | -1.765% |
| P3-MINI-01 | 2,115,176 / 1,063,186 | 1.9895x | 1178.684 / 1179.676 | +0.084% | 25.328574 / 12.938877 | -48.916% |
| **all 30** | **4,294,030 / 3,203,370** | **1.3405x** | **1178.764 / 1178.696** | **-0.006%** | **51.819608 / 38.962494** | **-24.811%** |

Per-workload energy delta ranges from **-48.956%** to **-1.694%** (equal-weight
mean -17.483%); average block power per workload is within -0.053% to +0.086%.
The earlier equal-power cycle proxy (-17.53% over the 30 power workloads) is
thus confirmed by the measured equal-weight mean (-17.48%); the weighted total
block energy delta is larger (-24.81%) because P3 workloads dominate baseline
energy and halve in duration.

Boundaries of this evidence: (a) q0..q3 only — top-level glue power is not
measured because its final ODB/DEF/SPEF lost the 13,498 top-port buffers;
packaged baseline top is ~1.05 mW (~0.09% of chip), so top-level and full-chip
totals remain HOLD; (b) the 30-workload baseline side uses the packaged
`work/power-30` final-view block values (validated against rebuilt baseline
gate replay on three seed-01 workloads within 0.043%), not 30 newly replayed
baseline gate traces; (c) the full 1000-record x2 post-route netlist replay and
Gate-level Nano replay remain HOLD (the exact replays here prove sample
equivalence to the rebuilt latency-3 boundary, not to the official latency-2
boundary file); (d) a fourth-workload set includes the extra P3 route-zero
stress ordinal 710 (12.28x sample) in addition to the 30 packed workloads.

## 4. Optimization design, prediction, ablation and side effects (B2, C, D)

### 4.1 Principle and bottleneck (C1, C2)

- **P1** computes attention QK dot products, selects top-k tokens, scales
  scores to Q5.11, runs online RNE softmax with the exponential LUT, and
  averages V to BF16.  **P2** performs the same operation split into 1/2/4
  partitions and merges partial softmax states with Q5.11/Q1.15 RNE.  **P3**
  computes MoE gate/up dot products, scales them to Q5.11, applies the SiLU
  LUT, requantizes q22 to INT8 with RNE and computes down projections, scales
  by the route weight and writes BF16.  CPU and GPU share the same INT8/
  INT32/Q5.11/Q1.15/BF16 contract and golden vectors; the GPU benchmark is a
  serial single-thread-per-block Vortex kernel whose performance is measured
  in mapped-RTL cycles, while CPU latency is not the optimization target here.
- Baseline P3 instruction/cycle profiling showed the dominant overhead was the
  runtime denominator-shift loop in `gpu_round_even_u64` (called for every
  power-of-two scale in scale-to-Q5.11 and q22 requantization).  On P3-MINI-01
  baseline rebuilt latency-2 RTL uses 18,856 instructions and 194,453 cycles (about
  9.8 cycles per instruction after ~27.5k startup overhead).  Removing 9,898
  unrolled shift-loop instructions predicts roughly 194,453 - 9,898*9.8 ≈
  97.5k cycles; measured fast-RNE was 98,238 cycles (+0.8% from prediction).
  For route-zero P3 rows, the whole gate/up/down computation is dead work, so
  the early exit predicts a drop to near startup (~25k cycles plus descriptor/
  output work); measured P3-MINI-06 is 28,084 cycles with 1,990 instructions
  on the same latency-2 local board (rebuilt latency-3 boundary sample: 30,028
  cycles, same output bits).

### 4.2 Prediction vs measurement and alternatives (B2.1-B2.3)

Prediction was derived from baseline-only instruction counts and the observed
~9.8 cycles/instruction slope (the same analytical model was used before
building the split variants; no standalone timestamped prediction file was
preserved, so this chronology is disclosed).  Fast-RNE predicted 97.5k vs
measured 98,238 cycles (+0.8%): the small miss comes from a slightly changed
instruction mix/cache behavior and the fixed command startup term; route-zero
predicted near the ~25k startup floor vs measured 28,084 cycles because the
row still performs descriptor/validation, 16-word output writes and primitive
handling.  The runtime-inline change (+0.15% overall) is within the cycle
noise/startup floor and was rejected rather than padded into the headline.
Measured comparisons are in the ablation table below.  Rejected/alternate
designs:

| option | effect / reason |
|---|---|
| `COURSE_PROMOTION_RUNTIME_INLINE=1` alone | P3-MINI-01 194,453 -> 193,964 cycles (~0.25%), below 1% target; no area/power benefit; rejected as headline |
| scale fast-RNE only | removes only `course_int32_scale_to_q5_11` shift-count loop; measurable partial gain (ablation table) |
| q22 fast-RNE only | removes only q22 power-of-two `gpu_round_even_u64` shift-count loop; measurable partial gain (ablation table) |
| route-zero only | helps only P3 rows with `route == 0.0f`; other rows unchanged; accepted as conditional exact specialization |
| **fast-RNE + route-zero** | both exact transformations; selected candidate `GPU-P3-A1-fast-rne-route-zero`; no hardware area increase (netlist unchanged), no new memory traffic (same output words), fewer fetched instructions |

### 4.3 Final 1000-record RTL performance result (D1)

Matched local rebuilt RTL baseline vs optimized candidate, frozen 1000-record
input image, same pinned simulator/runtime and one-case-per-process protocol
(`work/optimization/summary_full/`; `records.json`/`board.jsonl` contain
per-record seed, input SHA-256, cycle counts, output verification and
instruction counts).  Both boards are bit-exact against golden:
**baseline 1000/1000, candidate 1000/1000**.

| operator | n | exact baseline / candidate | geo cycle ratio | cycle gain | geo ratio (valid OK only) | gain (valid OK) | total cycles baseline -> candidate | total ratio | max slowdown |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| P1 | 330 | 330/330, 330/330 | 1.02513 | +2.51% | 1.03029 | +3.03% | 33,787,103 -> 32,806,772 | 1.02988 | +0.209% |
| P2 | 340 | 340/340, 340/340 | 1.04694 | +4.69% | 1.06007 | +6.01% | 40,234,833 -> 37,999,018 | 1.05884 | +0.661% |
| P3 | 330 | 330/330, 330/330 | 1.86269 | **+86.27%** | 2.26801 | **+126.80%** | 90,352,037 -> 42,409,320 | 2.13048 | -0.633% (all faster) |
| **all** | **1000** | **1000/1000, 1000/1000** | **1.25741** | **+25.74%** | **1.34400** | **+34.40%** | **164,373,973 -> 113,215,110** | **1.45187** | **+0.661%** |

By checklist category (all exact):

| category | n | baseline pass | candidate pass | geo cycle ratio | gain |
|---|---:|---:|---:|---:|---:|
| basic 01-12 | 360 | 360 | 360 | 1.32377 | +32.38% |
| numeric edges 13-24 | 360 | 360 | 360 | 1.32340 | +32.34% |
| layout/illegal 25-30 | 180 | 180 | 180 | 1.00609 | +0.61% |
| protocol 31+ | 100 | 100 | 100 | 1.29839 | +29.84% |

Overall geomean instruction ratio is 1.27420 (+27.42%); geomean of all
per-record cycle ratios is 1.25741 (+25.74%).  No record regresses more than
5%: 20 records are slightly slower (all 10 seeds of P1-MINI-18 and all 10
seeds of P2-MINI-18, scale-max rows, 0.19%-0.66% slower, max +0.661%):
candidate max speedup 12.06x, min speedup 0.99343x (P2-MINI-18 seed 10).
The wall-time `seconds` field in record JSON is only scheduling metadata and
is not used for any speedup; all ratios above are RTL PERF cycle counts.
The `summary_full/summary.json` `verify` block confirms zero baseline and zero
candidate mismatches; `records.json` holds the joined 1000-row table with
seeds and `input_sha256`.

### 4.4 Split ablation attribution (D3)

Matched 52-record subset (`work/optimization/ablation_ordinals.txt`) run on
each split variant against the same local baseline; every variant has
52/52 exact outputs (`work/optimization/ablation_summary/summary.json`).
This is a stratified attribution subset, not the full-1000 performance
estimate; the full board above is authoritative for D1.

| variant (only define(s) enabled) | exact | P1 gain | P2 gain | P3 gain | all-52 gain | interpretation |
|---|---:|---:|---:|---:|---:|---|
| `scale_only` (`FAST_SCALE`) | 52/52 | +2.829% | +4.812% | +37.792% | +17.730% | removes runtime shift-count loop in int32 scale-to-Q5.11; large P3 effect because P3 calls scale twice per gate/up element |
| `q22_only` (`FAST_Q22`) | 52/52 | +0.236% | +0.047% | +22.211% | +9.357% | removes runtime shift-count loop in q22 requantize; P3-heavy because q22 is used per SiLU/up pair |
| `route_only` (`P3_ROUTE_ZERO`) | 52/52 | -0.015% | -0.008% | +11.075% | +4.749% | only P3 route-zero rows exit early; P1/P2 are unchanged code (small negative is run-to-run/process layout noise within 0.015%) |
| `runtime_inline` (`RUNTIME_INLINE`) | 52/52 | +0.030% | +0.060% | +0.286% | +0.153% | rejected alternative; below 0.3% even on P3 |
| final candidate (`FAST_RNE` + `P3_ROUTE_ZERO`) | 52/52 | +2.471% | +4.396% | +100.215% | +38.597% | split effects overlap/non-additive; on the full board P3 +86.27% and all +25.74% |

The splits close each change separately: fast-RNE's two halves
(`scale_only`, `q22_only`) both contribute positively and exactly, the
route-zero early exit contributes only on P3 route-zero inputs, and the
runtime-inline alternative does not explain the gain.  The P3-MINI-01,
P3-MINI-06 (route-zero), and P3-MINI-02 (rows=2) spot measurements are:
baseline rebuilt P3-MINI-01 194,453 cycles / 18,856 instr -> candidate
99,007 / 9,040; baseline P3-MINI-06 338,625 / 33,448 -> candidate 28,084 /
1,990 (12.06x, all 32 output words zero as required); baseline P3-MINI-02
360,474 / 35,822 -> candidate 169,978 / 16,198.

**Experimental controls and measurement boundary (C3).**  Baseline and
candidate boards use the identical locked simulator/runtime/platform RTL,
identical frozen input image and seeds, identical one-launch-per-process
command and counter class 0.  The only difference is the candidate device
source/defines.  Outputs are checked bit-for-bit against the frozen golden on
every run, so skipped computation cannot be hidden by wrong outputs.  Local
rebuilt baseline cycles are used for all ratios because the packaged
`gpu.jsonl` cycles differ systematically (-8-9% due to the regenerated
OpenRAM/timing build); local baseline vs candidate is a matched comparison.
The ablation toggles one define at a time on the same candidate source and
all 52 subset records are exact.  All PERF cycles include the whole command
startup boundary (about 25-27k cycles for error/early-error cases); Nano RTL
instrumentation is applied identically to baseline and candidate, and SimX
vs RTL has its own explicitly separated table.  Transient `exit -11`
simulator process failures were detected, their incomplete record files were
removed, and only rerun complete records are included (no partial record is
counted as PASS).

### 4.5 Nano gain (D4)

SimX all 12 frozen questions: geometric-mean cycle speedup **1.3948x
(+39.48%)**, instruction speedup **1.4030x (+40.30%)**, 12/12 exact.  Full
12-question **RTL** baseline vs candidate: **12/12 exact**, geometric-mean
cycle speedup **1.396825x (+39.68%)**, instruction speedup **1.402951x
(+40.30%)**, total RTL cycles 132,751,799 -> 95,244,669.  Primary selected
metric is P3 full-session time: representative RTL q00 (with mcycle
observation) full-session speedup **1.4031x (+40.31%)**, first-token speedup
**1.5068x (+50.68%)**, mean inter-token speedup **1.3090x (+30.90%)**, exact
tokens and BF16 state hash.  Full 12-question RTL reconciliation is complete;
gate-level Nano remains HOLD (post-route netlist replay blocker), and SimX is
not used as a substitute for RTL cycles.

### 4.6 Costs and side effects (D5, B4)

- **Area / hardware**: 0 change; device software only; final netlist/DEF/SPEF/
  SDC and all physical view hashes unchanged from baseline sign-off.
- **Power / energy**: final physical-view power is 1179.81 mW average over 30
  workloads (baseline reimplementation vs packaged 1263.79 mW, -6.64%).
  Candidate gate-level SAIF power is measured for q0..q3 blocks on all 30
  packaged power workloads (section 3.5): total block energy 51.819608 ->
  38.962494 mJ (-24.811%), equal-weight mean energy delta -17.483%
  (range -48.956% to -1.694%), mean block power 1178.764 -> 1178.696 mW
  (-0.006%; per-workload power -0.053% to +0.086%).  Top-level power is
  excluded because the final top physical netlist lacks all 13,498 top-port
  buffers; top is ~1.05 mW (~0.09% of chip) in packaged baseline.  The earlier
  clearly-labelled equal-power cycle proxy (`work/optimization/energy_proxy.json`,
  -17.53% mean) is confirmed by the measured equal-weight mean (-17.48%) but
  is still not a full-chip claim.
- **Memory traffic**: output word count is unchanged (route-zero still writes
  16 BF16 words per P3 row); instruction fetch/cache traffic is reduced
  roughly with instruction count (e.g., P3-MINI-01 18,856 -> 9,040
  instructions; route-zero 1,990 instructions); full memory-request counters
  for the candidate board were not measured (disclosed, not hidden).
- **Regressions**: 20 records are slightly slower by 0.19%-0.66% (all 10
  seeds of P1-MINI-18 and P2-MINI-18, scale-max rows; max slowdown +0.661%),
  and **0 records** exceed the +5% threshold; P3 has no slower record (min
  speedup 1.00637x).  All 20 are reported in `summary_full/records.json`.
  Local official-boundary RTL boards were built with the official mapped
  boundary's icache `LATENCY=2` (`PIPE_EX=0`), while packaged
  `data/records/gpu.jsonl` cycles correspond to icache `LATENCY=3`
  (`PIPE_EX=1`), which the physical q2 block contains (section 3.5).  Example:
  P3-MINI-01 seed01 packaged 211,720 vs local latency-2 baseline 194,453;
  rebuilding the activity RTL with only `_param_ABA75_LATENCY` changed 2 -> 3
  reproduces packaged/golden baseline cycles exactly on four spot-checked
  workloads (ordinals 0/330/660/710: 104,582 / 112,569 / 211,720 / 368,795)
  with identical output bits.  All optimization ratios in this report use
  matched local baseline and candidate runs at the same boundary, never mixed
  packaged/local cycles; the full 1000-record physical-vs-official-latency-2
  equivalence remains HOLD.
- **Unfinished items / HOLDs**: full 1000-record pre/post post-route netlist
  replay, official latency-2 boundary vs physical latency-3 q2 equivalence,
  top-level physical power/full-top gate simulation (missing 13,498
  `top_port_buf` cells; top physical rebuild needed), and gate-level Nano
  replay remain HOLD as listed in section 0 and `STATUS.md`.  Eight
  baseline+candidate gate replays are exact; all 30 candidate gate replays on
  the packaged power workloads are exact and the 30-workload candidate block
  power is measured (section 3.5).  Full 12-question RTL Nano is complete
  exact (12/12, +39.68% RTL cycle speedup).

## 5. Checklist evidence map (GPU items)

| item | status | evidence in this workspace |
|---|---|---|
| A1.1 data types/numeric formats | PASS | section 1.1; `candidate/gpu-p3/student_mini.cu`, `platform_full.cu`; host + RTL boards |
| A1.2 ranges/saturation/K/splits | PASS | section 1.1; RTL boards cover all 1000 records including boundary/min/max/saturation; `summary_full/` |
| A1.3 RNE/saturation bit-exact | PASS | host verifier 1000/1000; RTL boards 1000/1000; split ablations exact |
| A1.4 version binding | PASS | section 1.2; `work/optimization/evidence.json` hash map; `SIGNOFF.md` toolchain |
| A2.1 basic function | PASS on RTL (netlist HOLD) | section 2.1; 1000/1000 candidate and baseline RTL exact; post-route HOLD |
| A2.2 numeric edge | PASS on RTL (netlist HOLD) | section 2.1; 1000/1000 exact |
| A2.3 layout/illegal input | PASS on RTL (netlist HOLD) | section 2.1; 1000/1000 exact |
| A2.4 protocol/recovery | PASS on RTL class 0 + baseline multi-class 90/90 (candidate post-route HOLD) | section 2.1; `SIGNOFF.md`; boards |
| A3.1 12 frozen questions | PASS (SimX 12/12 exact; full RTL 12/12 exact) | section 2.2; `nano_simx_summary.json`; `nano_rtl_summary.json`; `nano_rtl_q00_summary.json` |
| A3.2 open question behavior | PASS (frozen 12 questions include weather/greeting/identity/arithmetic; token records preserved) | `work/nano-gpu-summary.json`; `nano_simx_summary.csv` |
| A3.3 no fabrication | PASS for measured sessions | section 2.2; trained 256-token model outputs stored in logs |
| A3.4 explain why | PASS in this report | section 2.2 architecture/training explanation |
| A3.5 real execution RTL + post-route netlist | **HOLD** | RTL 12/12 exact + SimX 12/12 exact; gate-level Nano HOLD |
| A4.1 environment/commands | PASS for optimization run; full clean-room install not rerun | section 1.3; `SIGNOFF.md`/`STATUS.md`; `scripts/` |
| A4.2 seeds/input hashes | PASS | golden `gpu.jsonl` seeds/input_sha256; every board record JSON; Nano session hashes |
| A4.3 raw evidence | PASS | raw logs + record JSON + SHA-256 in `board_*/`, `nano_*`, `work/optimization/evidence.json` |
| B1.1 logical effort vs STA | PASS | section 3.1; `work/optimization/handcalc.json`, `q1_endpoint_fields.rpt` |
| B1.2 Elmore vs extracted | PASS | section 3.2; `elmore_macro_rdata27.json`, `q1_delay_probe.log` |
| B1.3 alphaCV2f power | PASS with deviation explained; 30-workload candidate block power measured | sections 3.3/3.5; `power_handcalc.json`; `gate_power_evidence.json`; `candidate_power_30/summary.json` |
| B1.4 explain deviations | PASS | sections 3.1-3.3/3.5; numeric error breakdown below |
| B2.1 predict first | partial (analytical model documented; no timestamped pre-file) | section 4.2; honest chronology disclosure |
| B2.2 verify prediction | PASS | section 4.2 and board/ablation tables |
| B2.3 compare alternatives/tradeoffs | PASS | runtime_inline vs split ablations vs route-zero; section 4.2/4.4 |
| B3.1 timing equations | PASS | section 3.4; `top-fullchip-sta-signoff.rpt` |
| B3.2 test conditions | PASS | section 3.3/3.4; tt 25 C 1.8 V, 10 ns, SAIF duration/activity |
| B3.3 correctness criterion | PASS | section 3.4; golden `gpu.jsonl`, exact comparison method |
| B4.1 one table one point | PASS | report organized by single-purpose tables |
| B4.2 units not mixed | PASS | cycles vs wall seconds explicitly separated; RTL PERF cycles used |
| B4.3 sources/unfinished | PASS | section 0/3.5/4.6/5 distinguishes reused baseline, new candidate, rebuilt latency-3 evidence, HOLDs |
| C1 principle/formats/CPU-GPU | PASS | section 4.1 |
| C2 bottleneck + measured change | PASS | section 4.1/4.3/4.4; instruction/cycle counts |
| C3 experimental controls | PASS | matched local RTL builds, same inputs/seeds, toggles, host verifier |
| C4 reflection/transfer | PASS | sections 3.1-3.3,4.6; deviation mechanisms and applicability |
| D1 operator speedup (GPU) | PASS (final matched 1000-record RTL table below) | `summary_full/summary.json` |
| D2 effective promotion (RTL + post-route) | **HOLD** (post-route 1000 netlist replay missing; 8/8 baseline+candidate + 30/30 candidate sample gate replays exact) | section 2.1/3.5; hardware unchanged; physical signoff reused with top-netlist defect caveat |
| D3 attribution/ablation | PASS | section 4.4; `ablation_summary/summary.json` |
| D4 Nano improvement | PASS measured (full-12 RTL 12/12 exact +39.68% geo; q00 primary full session +40.31%, first token +50.68%, per-token +30.90%; SimX +39.48%); gate-level HOLD | section 2.2/4.5; `nano_rtl_summary.json`, `nano_rtl_q00_summary.json`, `nano_simx_summary.json` |
| D5 costs reported fully | PASS with measurement boundaries disclosed | section 4.6; area 0, 30-workload candidate block power measured, top-level excluded/declared, traffic/cycles, regressions |

### 5.1 Main deviation numbers (B1.4 summary)

- Logical effort total: 4.581 ns hand vs 4.596 ns STA (-0.015 ns, -0.3%);
  largest stage errors: stage 0 +0.913 ns (hand overestimate due fixed
  buf_2 drive/slew), stage 11 -0.342 ns and stage 15 -0.268 ns (intrinsic/
  select/slew effects omitted by static logical effort).
- Elmore macro_rdata[27]: 25.846 ps hand vs 26.761 ps OpenSTA extracted net
  delay (-0.915 ps, -3.42%).
- Clock power: 113.575 mW hand wire-only switching vs 258.708 mW OpenROAD
  Clock switching (hand is 56.1% lower; missing 447.94 pF pin/internal load
  equivalent); OpenROAD also reports 340.880 mW Clock internal, making Clock
  total 599.588 mW, 50.8% of 1179.775 mW chip power.
- Simulator/package cycles: local official-boundary (icache latency-2)
  baseline P3-MINI-01 194,453 vs packaged `data/records/gpu.jsonl` 211,720
  (-8.2%); the difference is the one-stage icache latency mismatch (section
  3.5).  The rebuilt latency-3 boundary reproduces packaged baseline cycles
  exactly (211,720) on the spot-check; optimization ratios use matched local
  baseline/candidate runs at the same boundary, avoiding a mixed comparison.
- Gate replay/power: 8/8 baseline+candidate and 30/30 candidate replays are
  bit-exact (0 mismatches, 0 races) on fixed logical top + final q0..q3
  blocks; 30-workload candidate block energy is 51.819608 -> 38.962494 mJ
  (-24.811%, equal-weight mean -17.483%, range -48.956% to -1.694%), matching
  the earlier equal-power proxy mean (-17.53%) while mean block power is
  essentially unchanged (-0.006%).  Top-level excluded (missing top-port
  buffers).
