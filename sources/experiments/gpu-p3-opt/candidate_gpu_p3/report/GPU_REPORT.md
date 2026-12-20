# GPU P3 MoE Optimization and Re-Sign-off Report

Workspace: `D:\student-mini-v1-gpu-resign` (isolated; the protected package
`D:\student-mini-v1-cpu-gpu` and build tree `D:\student-mini-v1-cpu-gpu-build`
were not modified).  This report covers the GPU part of the personal grading
checklist (`清单-个人-设计与分析.md`) and the software-only P3 candidate
`GPU-P3-A1-fast-rne-route-zero`.

## 2026-12-19 官方 latency-2 全芯片重新签核（最新）

> 路径约定：本报告引用的暂存证据均在 `evidence/...`、`report/measurements/...`；仅复现命令和原始构建溯源保留的 `work/...` 指离线 workspace bundle 内路径（见 §1.3 “Staged evidence path mapping”）。

本工作区按官方 latency-2 raw-boundary（`project-banked.v`）与权威 GPU fault wrapper
`integration/student-mini/gpu_fault_physical_top.sv` 完成最新物理实现与全芯片签核；以下只列实测证据。

### 物理实现与全芯片 10 ns STA

- top（wide config `top-config-wide`）：run `0bd83ac5a5f70e1306ddd7d01a3c11959801083c2fc5115b6f9e8c4e245a1905`，
  result `/mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-0bd83ac5a5f70e13`，
  `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`，DRC 0、antenna 0，4 macros / 16442 signal pins audit pass。
- q0：run `d451f828f1b9c90801d9722a53eb3855a4eda0e236433f8c33dda3e16661818f`，
  result `evidence/official_latency2_evidence/completions/q0.json`，
  `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`，DRC 0、antenna 0，8 macros。
- q1：run `1917caf721293cfc049bed7f9ab9b0adfe22cda3521a6a4afd4cd2c63befd0fa`（`--resume-antenna`），
  result `evidence/official_latency2_evidence/completions/q1.json`，
  `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`，DRC 0、antenna 0，8 macros。最终物理库是在 pass8 路由上保留
  `buffer_r[35]` 时钟 skew cell，并对 `data_slice[5] ... macro_rdata[62]` 与 `net62318` 两条宏读数据
  路径添加 GCell 对齐的 met1–met4 直连 guide 走廊后 fresh DRT 重布；最终 `6_final.v` SHA-256
  `a7e0e25fc9f6dec4314247385373c9916955bdc8568a1e7f0deda0a33535a1e7`。修复前 pass8 路由因这两条 net
  的寄生电容退化（`0.0966→0.4195 pF`、`0.0253→0.3751 pF`）出现 19 条 setup 失败（worst `-2.687 ns`），
  未作为最终签核结果。
- q2：run `8a51a85eff141b9e290d8775ce2aba40466b16c6153a25b7c661b1725e071fe7`，
  result `evidence/official_latency2_evidence/completions/q2.json`，
  `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`，DRC 0、antenna 0，17 macros。
- q3：run `3050f1ae9b32d77f8e353dc5dc5d0d299c11a7252f36f44cef8e9c7888993b33`，
  result `evidence/official_latency2_evidence/completions/q3.json`，
  `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`，DRC 0、antenna 0，4 macros。
- 全芯片 10 ns STA（`scripts/run_student_mini_gpu_fullchip_sta.py`，绑定上述 top + q0..q3 的最终
  `6_final.{v,spef,sdc}` 与 4 个 SRAM library）：
  - completion：`evidence/official_latency2_evidence/completions/fullchip_sta.json`，
    状态 **`GPU_FULLCHIP_SIGNOFF_PASS`**；
  - **setup WNS = +0.020 ns，TNS = 0.000 ns；hold WNS = +0.055 ns，TNS = 0.000 ns**（10 ns 时钟）；
  - 使用 `fullchip_fixed.sdc`（对虚拟 `io_clock` 追加 `set_clock_latency 4.5`）；报告
    `fullchip.rpt`，日志 `sta.log`；elapsed `412.94 s`，peak RSS `3,609,427,968 B`；
    24 个绑定输入 SHA-256 校验通过。

### Gate-level replay 与功耗（官方 latency-2 final views）

- 重放引擎：在保持参考 `gatesim` 引擎零延迟事件语义、逐周期输出比较、race 计数、macro 模型与访问计数完全一致的前提下，编译了紧凑重放引擎 `gatesim_fast2`（完整 latency-2 replay 使用，SHA-256 `b50d91e17ae3f8b195727ed9c7f44443f98afaf39d9fb929c65d4d8a4092951f`，源码副本 `evidence/official_latency2_evidence/gate/gatesim_fast2.cpp`）：
  加载时把 `355,437 / 658,708` 个 unary identity/inverter 门折叠为每 net 的 source+parity alias，并把纯时钟树折叠为 `clk_i` 极性（每个时钟沿只触发预计算的低/高沿 flop 与 macro clock 事件）；原程序 `nets=767157, elements=658708, flops=105416, macros=37` 压缩为 `nets=411720, elements=303271, flops=105416, macros=37`，net value 位打包、fanout metadata 内联前两级 fanout/ffan，最后两级用 20/17-bit sentinel 与 overflow 列表；不产生 SAIF/toggle 计数。
- Nano RTL 调度根因修正：Nano gate replay 首轮在 q00..q11 于 cycle 66117–67054 出现相同数据位段 mismatch（首错 q00 cycle 66435 bits 924..1243，均为同地址 cache line writeback 数据的低 320 bit）。根因是 OpenRAM behavioral model 的 Verilator 调度语义：同一 macro 同一时钟沿对同一地址同时发生 read/write 时，read 端口在 active 区域先捕获写前（old）memory 值，而最初的紧凑/参考引擎 `process_edge()` 先执行 write 再执行 read，读到了 new 值。仅在 `process_edge()` 中把 macro read 事件调整到 write 事件之前（`gatesim_fast3`，SHA-256 `fdb31cb6b50d927e12b8a71e26cdddadbcbdac1b8275be3c6dfe0c8108b8c167`，源码副本 `evidence/official_latency2_evidence/gate/gatesim_fast.cpp`），其余门级/宏模型/检查逻辑不变；q00 prefix 66k/200k 与全部 12 题完整 replay 均转 exact。
- 引擎等价性交叉验证：对参考引擎已完成并保存 `gatesim.json` 的全部 `33/33` 个 canonical 官方 latency-2 样本重放（30 candidate + 3 baseline，合计 `3451768` cycles）分别用 `gatesim_fast2` 与 `gatesim_fast3` 重跑并逐字段比较：`cycles`、`checked_cycles`、`mismatched_cycles`（全 0）、`races`（全 0）、`macro_read_write_conflicts`、`windows`、`macro_reads`、`macro_writes` 全部一致，`failures=0`。汇总：`evidence/official_latency2_evidence/gate/replay_engine_validation.json` 与 `replay_engine_nano_validation.json`。
- 完整 `1000×2` gate-level replay（官方 latency-2 final views，2026-12-19 实测完成，引擎 `gatesim_fast2`）：
  - baseline **1000/1000** + candidate **1000/1000** 共 **2000/2000** 全部精确；`mismatched_cycles=0`、`races=0`；
  - 累计 cycles `284412526`（baseline `167784943` + candidate `116627583`），累计 checked cycles `284396526`；candidate checked cycles 范围 `27976–306996`，baseline checked cycles 范围 `28134–365114`；
  - 2000 条源 trace 的 `record.json` 全部 `complete=true, exit_code=0`，输出 bits 与 golden `1000×2` 逐条一致（`outputs_match_golden_count=2000/2000`）；六个 `[0:1]→[1:0]` memory 握手端口交换与“无端口删除”检查 `2000/2000`；源 trace SHA-256 校验 `2000/2000`（读取 `2110273917` byte）；
  - 每个 trace 的 `replay_record.json` 记录 original/adapted trace SHA、端口交换列表、engine SHA、原始/压缩计数与窗口统计；汇总：`evidence/official_latency2_evidence/gate/replay_full_summary.json` 与 `replay_full_verified_summary.json`。
- 完整 gate-level Nano `12/12` 题 replay（2026-12-19 实测完成，引擎 `gatesim_fast3`，修正 macro read-before-write 调度）：
  - q00..q11 全部精确：`mismatched_cycles=0`、`races=0`，累计 cycles `95290216`，累计 checked cycles `95290120`；
  - 12 条 candidate Nano RTL 端口 trace 逐周期全部输出 exact（含 host/memory 输出）；RTL 日志 `STUDENT_NATIVE_GPU_COMPLETE` 12/12；RTL 日志 token 与 `nano_rtl_summary.json` 期望 token 12/12 完全一致；
  - token 序列：q00: [23, 52, 109, 4]; q01: [23, 52, 109, 4]; q02: [23, 52, 109, 4]; q03: [67, 73, 58, 30, 68, 8, 4]；q04: [67, 73, 58, 30, 68, 8, 4]; q05: [67, 73, 58, 30, 68, 8, 4]; q06: [67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]；q07: [67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]; q08: [67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]; q09: [92, 16, 15, 8, 4]；q10: [92, 16, 15, 8, 4]; q11: [92, 16, 15, 8, 4]；
  - 汇总：`evidence/official_latency2_evidence/nano/nano_full_summary.json` 与 `nano_verified_summary.json`。
- 功耗（官方 latency-2 final views，OpenROAD `report_power` + exact gatesim SAIF；不估测缺失活动）：
  - q0..q3 block power（30 candidate workloads，block final ODB/SDC/SPEF + 从 exact replay 提取的 block SAIF；OpenRAM `internal_power` 剔除，保留 macro leakage 与引脚电容）：平均 block power **1004.229098 mW**，总 block energy **30.611542 mJ**；30×4 blocks 共 1,471,680 个未注释 pin 全部是物理 only `ANTENNA_*` diode，非天线未注释 pin 为 0（含二极管 pin annotation `96.345%`–97.713%）。汇总：`evidence/official_latency2_evidence/power/power30_cand_summary.json`。
  - top-level/glue power（同一 30 candidate workloads 的 canonical `window.saif` 在 `vortex_physical_top` 全层次 scope；top final ODB/SDC/SPEF，top view 含 1139 个顶层 buffer/inverter、4 个 block macro instance 与 fill/tap/diode physical cells；4 个 block abstract liberty 均无 `internal_power`/`leakage_power` group，故不重复计入 block 内部功耗）：平均 **1.208588 mW**（总 top energy **0.036841 mJ**），占 full-chip 平均功耗 **0.1202%**；每个 workload 未注释 pin 为 `91` 个物理 `ANTENNA_*` diode，非天线未注释 pin 为 0（含二极管 pin annotation 最小 `99.5703%`）；跨 `33` 个 top 视图 workload 共 `3003` 个未注释 pin 全部为 `ANTENNA_*` diode（非天线 `0`）。汇总：`evidence/official_latency2_evidence/power/power_top_summary.json` 与 `power_top_records.json`。
  - full-chip total（层次划分：q0..q3 block 内部功耗 + top-level/glue+顶层互连+block pin 电容功耗；block 内部不在 top ODB，block abstract liberty 无内部/漏电功耗 group 避免重复计数）：
    - 30 candidate workloads 平均 **1005.437686 mW**，总 energy **30.648382 mJ**（其中 blocks `1004.229098 mW` / `30.611542 mJ`，top/glue `1.208588 mW` / `0.036841 mJ`）；
    - 3 个 seed-01 workload 配对（ordinals `0/330/660`）：base full-chip 平均 **1005.130883 mW**、总 energy **4.053486 mJ**；candidate 平均 **1005.426726 mW**、总 energy **3.060451 mJ**；平均 power `+0.029%`（range `-0.019% .. +0.126%`），总 energy `-24.498%`（equal-weight mean `-17.184%`，range `-48.189% .. -1.613%`）；
    - 汇总：`evidence/official_latency2_evidence/power/power_fullchip_summary.json`（含 `power_paired3_record` 已有的 block-level paired3 对照）。

### 开放问题 GPU RTL 实测（A3.2, A3.3, A3.4）

- 在 candidate GPU RTL 上实跑未冻结开放问题「根号5」：从冻结 q00 输入镜像按相同大小/layout 派生（1,066,432 bytes，仅 patch `user.utf8` 与 `prompt.tokens.u32`，不含 golden），host Reference 预测 tokens `[67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]`、解码文本 `我无法获知实时天气。`（模型无事实/天气知识库，为训练分布 fallback 模式）。
- Candidate GPU RTL 实测结果：`complete=true`、`output_complete=true`、`returncode=-11`（`STUDENT_NATIVE_GPU_COMPLETE`/`status=0`/11 条 token/PERF 均已输出，-11 发生于随后 CHIP uninitialize teardown；两次运行输出一致）、tokens `[67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]`（与 host 预测逐 token 一致）、解码文本 `我无法获知实时天气。`、完整日志/哈希见 `evidence/nano_open_questions/root5/record.json`（run.log SHA-256 `f9f6db6d3fe31c8a7d78622b2e582a7ee8a668b779d5b9c3cd185dc0e76feca2`，image SHA-256 `ba953cd286ce0d9001a50a4b30e2f9564b6298384f962e17e5926e161ce3e656`）。
- 补充开放问题「明天天气怎么样？」（使用冻结 q06 的更大 user/prompt 段布局派生输入镜像，tokens 仍只来自输入）：candidate GPU RTL `complete=true`、`output_complete=true`、`returncode=-11`（日志已输出 `STUDENT_NATIVE_GPU_COMPLETE`/`status=0`/11 条 token/PERF，-11 发生于随后 CHIP uninitialize teardown，已披露）、实际墙钟 596.1 s、tokens `[67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]`、解码文本 `我无法获知实时天气。`；record/manifest/log 在 `evidence/nano_open_questions/tomorrow_weather/`。该问题为未冻结天气类问题，模型按学到的诚实 fallback 模板回答无法获知实时天气（不编造实时数据），与冻结题中其他问候/身份/算术模板不同，可验证非「同一句话应付所有问题」。
- **开放问题布线后门级复现（A3.5 补充）**：对 `root5`、`tomorrow_weather` 的 RTL 端口 trace 用 `gatesim_fast3` + 官方 latency-2 final-view gate program 做逐周期门级 replay，两者全部 exact（`mismatched_cycles=0`、`races=0`、qualified outputs 与 RTL trace 逐周期一致；root5: cycles=10548674 checked=10548666 mismatched=0 races=0 tokens_match_rtl=True; tomorrow_weather: cycles=13361364 checked=13361356 mismatched=0 races=0 tokens_match_rtl=True）；RTL tokens 与门级复现输入/输出一致，汇总 `evidence/nano_open_questions/open_question_gate_summary.json`（每题目 `gate_replay/replay_record.json`、`gatesim.json`）。

### 未完成项与披露

- 无未完成项：官方 latency-2 视图的 full `1000×2` gate-level replay、full `12/12` Nano gate-level replay、top-level/glue 与 full-chip total power 均已实测完成；先前 HOLD 全部关闭。
- 披露：完整 `1000×2` latency-2 重放使用经 `33/33` 参考引擎样本逐字段验证的紧凑引擎 `gatesim_fast2`（SHA-256 `b50d91e17ae3f8b195727ed9c7f44443f98afaf39d9fb929c65d4d8a4092951f`）；Nano 重放使用修正同沿 macro read/write 冲突顺序（read-before-write，与 Verilator OpenRAM 模型一致）的 `gatesim_fast3`（SHA-256 `fdb31cb6b50d927e12b8a71e26cdddadbcbdac1b8275be3c6dfe0c8108b8c167`，同样经 `33/33` 参考引擎样本逐字段验证）。两个引擎均省略 SAIF/toggle 计数；`gatesim_fast3` 的调度修正仅影响同 macro 同地址同沿冲突的 read 返回值，官方 latency-2 样本/完整输出不受影响，而 Nano 完整 trace 需要该修正。power 仅对 30 candidate workloads 与 3 个 seed-01 配对 workload 测量（block + top-level/glue 层次划分），不覆盖 1000 条 workload 的功耗；OpenRAM SRAM `internal_power` 因库模型无效被剔除，仅保留 macro leakage 与引脚电容。旧 Dec-15 latency-3 / 旧物理视图结果仅保留为历史诊断记录。所有证据副本位于 `evidence/official_latency2_evidence/`；`evidence/evidence.json` 与 `evidence/gate_power_evidence.json` 已写入更新后的 `official_latency2_resignoff`。

## 0. 当前交付状态总览（官方 latency-2，2026-12-19）

| item | status | evidence |
|---|---|---|
| Baseline GPU physical implementation (top + q0..q3) | **PASS**：全部 `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`，DRC 0、antenna 0，macro/PDN audit pass | `evidence/official_latency2_evidence/completions/{top,q0,q1,q2,q3}.json`；`evidence/official_latency2_evidence/completions/{top,q0,q1,q2,q3}.json` |
| Full-chip 10 ns STA on official latency-2 final views | **PASS**：setup WNS **+0.020 ns** / TNS 0，hold WNS **+0.055 ns** / TNS 0 | `official_latency2_evidence/completions/fullchip_sta.json`，`official_latency2_evidence/fullchip_sta/fullchip.rpt` |
| Post-route gate-level replay, 1000×2 | **PASS**：baseline 1000/1000 + candidate 1000/1000，共 **2000/2000 exact**，0 mismatched cycles、0 races，2000/2000 源 trace SHA-256/输出校验通过 | `official_latency2_evidence/gate/replay_full_verified_summary.json` |
| Gate-level Nano 12/12 | **PASS**：12/12 exact，0 mismatches、0 races，RTL tokens 12/12 一致 | `official_latency2_evidence/nano/nano_verified_summary.json` |
| Full-chip power / energy (30 candidate + 3 paired seed-01) | **PASS**：30 candidate 平均 **1005.437686 mW**、总 energy **30.648382 mJ**；paired3 base→cand power **+0.029%**、total energy **−24.498%**、mean energy **−17.184%** | `official_latency2_evidence/power/power_fullchip_summary.json`、`power30_cand_summary.json`、`power_top_summary.json` |
| Protocol MINI-31/32/33 four places (MINI-31 backpressure / MINI-32 hold / MINI-33 reset-recovery) | **PASS**：baseline RTL / candidate RTL / baseline routed / candidate routed 各 90/90；RTL 记录覆盖 class 0/4/7 全部 270 runs，routed 90/90 为真实协议桥 RTL trace 在官方 latency-2 routed program 上逐周期 exact replay（baseline 18,928,700 checked cycles、candidate 12,863,513 checked cycles，0 mismatched、0 races） | `report/measurements/a24_gpu_protocol_qualification.json`；`report/logs/gpu_protocol_a24/` |
| RTL boards, baseline vs candidate, 1000 records | **PASS exact**：两板均 1000/1000；整体 geo cycle **+25.74%**，P3 **+86.27%** | `evidence/raw/summary_full/summary.json` |
| Nano SimX / RTL, 12 frozen questions | **PASS exact 12/12**：SimX geo cycle **+39.48%**；RTL geo cycle **+39.68%**（132,751,799→95,244,669 cycles） | `evidence/nano_simx_summary.json`、`nano_rtl_summary.json`、`nano_rtl_q00_summary.json` |
| Open question GPU RTL runs (根号5 / 明天天气怎么样？) (A3.2/A3.5) | **A3.5 PASS; A3.2 = 0/1**：candidate GPU RTL 对两个未冻结开放问题均完成运行并留存 tokens/答案/日志，post-route gate replay exact（0 mismatched/0 races）；root5 返回天气模板“我无法获知实时天气。”，答非所问，A3.2 按清单记 0/1；tomorrow_weather fallback 合理；A3.3 不编造、A3.4 已解释保持支持 | `evidence/nano_open_questions/root5/record.json`、`evidence/nano_open_questions/tomorrow_weather/record.json`、`evidence/nano_open_questions/open_question_gate_summary.json` |
| Host functional pre-check (1000 records) | **PASS** 1000/1000（supporting only，不作为 RTL/门级替代证据） | `work/optimization/host_verify_base.log`、`host_verify_p3fast.log` |

The candidate `GPU-P3-A1-fast-rne-route-zero` is **software-only** (device kernel source, no RTL/netlist
change).  Baseline and candidate therefore share the same official latency-2 final routed
netlist/DEF/SPEF/SDC; no new hardware timing closure claim is made for the software change.  Earlier
Dec-15 latency-3 / old-ECO-view diagnostics and the old top-port-buffer/gate-replay HOLD notes are
archived as superseded history in `SIGNOFF_HISTORY.md` and `STATUS_HISTORY.md` (raw logs remain under
`evidence/`); they are not current conclusions.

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
1000 records bit-for-bit for baseline and candidate (`work/optimization/host_verify_base.log`, `host_verify_p3fast.log`: 1000/1000 pass), and the full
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
| official raw boundary / wrapper | `inputs/sources/build/student-mini/gpu-macro-boundary/44d8dbca3cea9d0a3d05b3fbfaf75e94a8ce94d40f466d75eb5f850d909b3a47/project-banked.v`；`integration/student-mini/gpu_fault_physical_top.sv` |
| official final physical views | top `evidence/official_latency2_evidence/completions/top.json`；q0 `...q0/student-mini-gpu-block-final-c863e9f38d0713b6`；q1 `...q1/student-mini-gpu-block-final-35f0066d46ff759a`；q2 `...q2/student-mini-gpu-block-final-9e4cc74b5dbf4d0a`；q3 `...q3/student-mini-gpu-block-final-267adda3ab6e476a` |
| full-chip sign-off completion | `evidence/official_latency2_evidence/completions/fullchip_sta.json`（`GPU_FULLCHIP_SIGNOFF_PASS`） |
| gate replay engines | `gatesim_fast2` SHA-256 `b50d91e17ae3f8b195727ed9c7f44443f98afaf39d9fb929c65d4d8a4092951f`（1000×2 replay）；`gatesim_fast3` SHA-256 `fdb31cb6b50d927e12b8a71e26cdddadbcbdac1b8275be3c6dfe0c8108b8c167`（Nano replay）；源码副本与 33/33 参考引擎校验在 `evidence/official_latency2_evidence/gate/` |
| official evidence copies | `evidence/official_latency2_evidence/`（completions / fullchip_sta / gate / nano / power） |
| all measured file hashes | `evidence/evidence.json` (`files` map) |
| independent version-binding sheet | `version_binding.json` (hardware/final-view hashes, model/model-card + PTQ checkpoint hashes, test vectors, toolchain, engines) |

### 1.3 Reproducibility, environment and one-command clean-room entry (A4)

**Environment and dependencies.**  The canonical execution environment is WSL Ubuntu with
OpenROAD 26Q2 (`/home/qunqing/openroad-deb/usr/bin/openroad`), OpenSTA 3.1.0, Yosys 0.71,
locked ORFS `/home/qunqing/orfs-aabf2a/flow` (commit `aabf2a39`), locked OpenRAM
`/home/qunqing/openram-locked` + `/home/qunqing/OpenRAM`, CIEL sky130A PDK, and the rebuilt
Vortex 3.0 / v3.0.1 toolchain under `/mnt/d/open-soc-ai-labs-vortex-tools` and `third_party/`
(Verilator 5.046, riscv32-unknown-elf-gcc 12.2.0, LLVM/clang 20.1.8, chipStar, POCL, Mesa,
sv2v v0.0.13, libc32/libcrt32; split parts reconstructed/verified by `scripts/verify_parts.sh`
and `scripts/assemble_toolchain.sh`, upstream install reference `scripts/show_toolchain_install.sh`).
`scripts/env.sh` pins the tool paths.  Frozen read-only inputs are the source package
`/mnt/d/student-mini-v1-cpu-gpu` (golden `data/records/gpu.jsonl`, Nano images/checkpoint), the
frozen GPU input image `work/optimization/inputs.bin` (1000×1936 bytes) and the official
latency-2 raw-boundary + GPU fault wrapper.  Heavy scratch artifacts are written outside the
workspace under `/mnt/e/planA_gate_lat2_full` (override `GPU_LAT2_BASE`) and
`/mnt/e/planA_nano_traces`.

**Staged evidence path mapping (包内证据路径映射).** All evidence citations in this report point to
staged files inside this package: `evidence/official_latency2_evidence/...`,
`evidence/raw/summary_full/{summary.json,records.json}`, `evidence/raw/board_*`,
`evidence/raw/nano_*`, `evidence/raw/gate_full_replay/{base,cand}-XXXX/{replay_record.json,gatesim.json,gatesim.log}`
(2000 traces), `evidence/raw/nano_gate_full/q00..q11/...` (12 questions), `evidence/nano_open_questions/...`,
`evidence/ablation_full_summary/...`, `evidence/variant_power/...`, `evidence/b2_preregistration/...`,
`evidence/logs/...`, and top-level summaries under `evidence/*.json`; original hand-calculation inputs are
also copied under `report/measurements/` where applicable. The heavy final routed netlists/SPEF/SDC/ODB,
the frozen `inputs.bin`, and original `work/runs/...`, `work/orfs/...`, `work/planA_flat/...` build paths
appearing in the reproduction commands and provenance notes refer to the offline workspace bundle
(`evidence/offline_bundle/gpu_official_latency2_workspace_bundle.tar.gz`, hydrated by
`scripts/gpu_offline_bundle.py`); their bindings are recorded in `version_binding.json`,
`evidence/official_latency2_evidence/completions/{top,q0,q1,q2,q3,fullchip_sta}.json` and
`evidence_manifest.json`.

**Repository-root one-click entry.** `reproduce_latest.sh` (default `GPU_FULL_CHAIN=auto`) was executed end-to-end on 2026-12-20 with the default entry: CPU reproduction PASS, cleanroom environment check PASS, GPU official 1/9–9/9 PASS (full-chip 10 ns STA, final-view gate program, 1000?2 gate replay 2000/2000 exact with canonical status 2000/2000, Nano 12/12 gate exact, 30+3 power, 83/83 deliverable checks), ending `ALL LATEST CPU+GPU CHECKS PASSED (reproduce_latest.sh).`, `EXIT=0`; log `sources/experiments/p3-opt/candidate_nano_sw/report/logs/reproduce_latest_default_full_20261220.log`. It runs the CPU one-click reproduction and, when the canonical full workspace (`GPU_WORKSPACE` or `/mnt/d/student-mini-v1-gpu-resign`) or an offline workspace bundle (`--bundle`/`GPU_FINAL_VIEW_BUNDLE`) is present, automatically continues with the complete official latency-2 GPU chain (cleanroom check + full-chip STA, final-view gate compile, 1000x2 gate replay, Nano 12/12, 30+3 SAIF power) in the same invocation; only when the full workspace/final views are absent does it fall back to staged manifest/hash verification. It runs the CPU one-click reproduction
(`sources/experiments/p3-opt/candidate_nano_sw/report/one_click_reproduce_cpu.sh`) followed by this
staged GPU one-click (`one_click_reproduce_gpu.sh`: manifest hash check, seed/input binding checks,
raw per-record evidence checks, 83-check deliverable verifier and official log check). The root
`Dockerfile` executes the same entry in a clean Ubuntu 24.04 container (installing the minimal
python3/gcc/libc6-dev/libstdc++6/ca-certificates set) so `docker build` + `docker run` reproduces
the CPU RTL/host results and verifies the GPU evidence in one pass. Full GPU official EDA chain
(full-chip STA, final-view gate compile, 1000x2 gate replay, 30+3 power) still requires the original
workspace/final views and OpenROAD/ORFS/Vortex toolchain; opt in explicitly with
`GPU_WORKSPACE=<workspace> bash one_click_reproduce_gpu.sh` or `scripts/reproduce_gpu_optimization.sh official`. The staged one-click run log is packaged at `evidence/logs/one_click_reproduce_gpu_20261219.log` (`ALL GPU STAGED CHECKS PASSED`, 83/83 checks, raw board=2000/nano=48/gate_traces=2000/nano_gate=12/ablation_rows=4000).

The same entry auto-detects the canonical full workspace (`/mnt/d/student-mini-v1-gpu-resign`), `GPU_WORKSPACE=<path>`, or the in-tree offline bundle: `bash reproduce_latest.sh --full` verifies/hydrates the bundle when the workspace is absent, then runs `cleanroom_bootstrap.sh check` (automatically falling back to `bootstrap --install-system` when pinned tools are missing, unless `GPU_BOOTSTRAP=0`) followed by `reproduce_gpu_optimization.sh official` (full-chip 10 ns STA, final-view gate compile, 1000x2 gate replay, Nano 12/12, 30+3 power) in one pass; `bash reproduce_latest.sh --full-check` runs the CPU/GPU staged checks plus the fast cleanroom tools/inputs/final-view check. The cleanroom check was re-run on 2026-12-19 with EXIT=0 (log `evidence/logs/cleanroom_check_20261219.log`). The full `bash reproduce_latest.sh --full` one-click chain was actually executed end-to-end on 2026-12-20 in the canonical full workspace: CPU reproduction PASS, cleanroom environment check PASS, GPU official 1/9–9/9 PASS (full-chip 10 ns STA, final-view gate program, 1000×2 gate replay 2000/2000 exact, Nano 12/12 gate exact, 30+3 power, 83/83 deliverable checks), `ALL LATEST CPU+GPU CHECKS PASSED (reproduce_latest.sh).`, `EXIT=0`; complete log at `sources/experiments/p3-opt/candidate_nano_sw/report/logs/reproduce_latest_full_20261220.log`. The `--full` rerun path is idempotent: compile writes to `$LAT2_BASE/program` (`--out $LAT2_BASE`), `compile.log` is overwritten, and power30/paired3 reuse completed per-workload `power.json + annotation.rpt` outputs.

**Offline minimal final-view / workspace bundle (A4.1 boundary closure).** The staged package ships both
`scripts/gpu_offline_bundle.py` (`pack|verify|hydrate`, Python 3 standard library only) and the packed
archive itself transported as nine git-tracked parts under
`evidence/offline_bundle/parts/gpu_official_latency2_workspace_bundle.tar.gz.part00..08`
(each <= 90,000,000 bytes; reassembled automatically by `gpu_offline_bundle.py ensure`/one-click to
`evidence/offline_bundle/gpu_official_latency2_workspace_bundle.tar.gz`,
**759,102,796 bytes**, SHA-256
**`a8b8524c9cf77b871b92f26eed337e1f94126be8f77dbf1c652ed1673d6d2166`**), together with
`evidence/offline_bundle/workspace_bundle_manifest.json` (14,197 file members + 14 symlink members,
4,015,628,056 bytes uncompressed; `gpu_offline_bundle.py verify` returned `status: PASS`). The bundle
contains only the minimal overlay needed by the official latency-2 chain: the five final views (`top` +
`q0..q3` `6_final.{v,sdc,spef,odb}` and block abstract `_typ.lib`/`.lef`), the five guarded
`completion.json`, macro models/liberty files, `planA_flat` config files, frozen `inputs.bin`, Nano
questions/images and minimal activity/native runtime libraries, `scripts/`/`integration/student-mini/`/
`inputs/sources/scripts/`, and the small evidence summaries used by the post-run builders.
`one_click_reproduce_gpu.sh --full` and root `reproduce_latest.sh --full` auto-detect the in-tree archive,
verify its size/SHA-256/members, hydrate it to `/mnt/d/student-mini-v1-gpu-resign` when absent, and run
the cleanroom check (auto-running `cleanroom_bootstrap.sh bootstrap --install-system` if pinned tools are
missing, unless `GPU_BOOTSTRAP=0`) plus the full official chain. On a clean machine:

```bash
# in-tree archive auto-detected: verify+hydrate if workspace absent, then cleanroom check/bootstrap + full official chain
bash one_click_reproduce_gpu.sh --full
# or from repo root (CPU + GPU): bash reproduce_latest.sh --full
# optional explicit override of the archive path:
GPU_FINAL_VIEW_BUNDLE=/path/gpu_official_latency2_workspace_bundle.tar.gz bash reproduce_latest.sh --full
# verify the in-tree archive against the packaged manifest (no need to extract)
python3 scripts/gpu_offline_bundle.py verify \
  --bundle evidence/offline_bundle/gpu_official_latency2_workspace_bundle.tar.gz \
  --manifest evidence/offline_bundle/workspace_bundle_manifest.json
# optional: rebuild the archive from a full workspace (WSL/Linux)
python3 scripts/gpu_offline_bundle.py pack --workspace /mnt/d/student-mini-v1-gpu-resign \
  --out /path/gpu_official_latency2_workspace_bundle.tar.gz \
  --manifest-out evidence/offline_bundle/workspace_bundle_manifest.json
```

`one_click_reproduce_gpu.sh --full/--full-check` accepts `--bundle <tar.gz>` or
`GPU_FINAL_VIEW_BUNDLE=<tar.gz>` (and auto-detects the staged default path); when
`/mnt/d/student-mini-v1-gpu-resign/work/optimization/inputs.bin` is missing it verifies and hydrates the
bundle into the canonical workspace path required by the frozen helper scripts, then executes
`cleanroom_bootstrap.sh check` and `reproduce_gpu_optimization.sh official` (STA → gate program compile →
compact engine validation → 1000×2 activity/gate replay → Nano 12/12 → 30+3 SAIF power → evidence refresh/verifier).
The lightweight default `bash one_click_reproduce_gpu.sh` remains the staged manifest/raw/seed/83-check
verification and still passes in a clean checkout without the heavy bundle or EDA tools.

**One-command entry and pinned clean-room bootstrap.**  `scripts/cleanroom_bootstrap.sh`
(`check|bootstrap|all`, options `--install-system`, `--rebuild-physical`) validates or installs the pinned
dependencies (ORFS `aabf2a397059704f68ddafe7e2c8bd1a0e7c65f5`, OpenROAD `26Q2-1164-g08f67ee5ec`,
OpenSTA 3.1.0, Yosys `0.71+185` git `0511be530`, OpenRAM `b2b069ce119d1488cbe6883b2240bceb5c7ce29a`,
sky130A CIEL `120b0bd69c745825a0b8b76f364043a1cd08bb6a`, Vortex v3.0.1 split parts verified by
`scripts/verify_parts.sh`/`assemble_toolchain.sh`, frozen source/golden and official final views) and
`all` then calls `scripts/reproduce_gpu_optimization.sh official`; `check` was run successfully in this
workspace (logs: `evidence/logs/cleanroom_check.log` -> `[cleanroom] environment check PASS`;
staged copy `evidence/logs/cleanroom_check.log`).  `scripts/reproduce_gpu_optimization.sh verify`
was also run end-to-end and logged to `evidence/logs/reproduce_verify.log`
(83/83 deliverable checks PASS, host functional 1000/1000, summary/ablation rebuild, final
`GPU optimization evidence verification complete.`; staged copy `evidence/logs/reproduce_verify.log`).
Missing Yosys is auto-downloaded from the pinned oss-cad-suite `20261202` release URL;
missing Vortex source/toolchain split parts are downloaded from the pinned Vortex v3.0 commit
`7fe19369587c087f902c3e2bc2add612aa910a95` and prebuilt toolchain commit
`203a9ec5a05930e126338e4d411913844d861b35` and SHA-1-verified against the mirrored manifests in
`scripts/cleanroom_manifests/`; the OpenROAD deb is SHA-256-verified against
`f3f1eeaa18f327503f72cc45dcef5b1514ec2e89726ec53b4553bf4f951168a3`; a copy is bundled at
`vendor/openroad_26Q2-1164-g08f67ee5ec_amd64.deb` and is auto-selected by
`one_click_reproduce_gpu.sh --full` (exported as `OPENROAD_DEB`) and by
`cleanroom_bootstrap.sh` when `OPENROAD_DEB`/`OPENROAD_DEB_URL` are not supplied,
with its apt runtime dependencies installed automatically on clean machines
(`OPENROAD_DEB`/`OPENROAD_DEB_URL` overrides still take precedence); `--rebuild-physical` runs the locked ORFS top/q0..q3 flows before
the official chain.  `scripts/reproduce_gpu_optimization.sh` supports:
- `env` — checks/prints tool and input availability;
- `verify` — runs the self-contained `scripts/verify_gpu_deliverables.py` (works offline in a
  clean checkout of this deliverable snapshot: recomputes/cross-checks every official evidence
  summary, hash, hand calculation, trade-off table, open-question record and report number) and,
  when the full workspace inputs/mounted views are present, also reruns the host verifier and all
  summary/hand-calculation builders;
- `full` — rebuilds the baseline/split/final device variants and reruns the 1000-record RTL
  boards plus the 52-record ablation (slow);
- `official` — reruns the complete official latency-2 chain in order: full-chip 10 ns STA →
  final-view gatesim program → compact engine validation builds → base/candidate activity RTL
  traces (1000 each) → full 1000×2 gate replay → Nano candidate traces + 12-question gate
  replay → 30-workload + paired3 block SAIF power and top/glue power → verified summaries +
  evidence copies → hand calc/trade-off table → self-contained verifier.

**Actual 2026-12-19 `official` run and production logs.**  `reproduce_gpu_optimization.sh official`
was executed end-to-end in this workspace and logged to `evidence/logs/official_reproduce_20261219.log`
(staged `evidence/logs/official_reproduce_20261219.log`): full-chip 10 ns STA and 30+3 workload
power were re-run, engine/program/current checks ran, and the final summary closed with
`{"checks": 83, "errors": [], "ok": true}` and `Official latency-2 GPU reproduction complete.`
(`EXIT=0`).  Activity traces and already-produced full gate/Nano replays were resumed by their
hash/completeness checks (the driver skips only complete records whose source-trace hash and
engine hash match; `ACTIVITY_FORCE=1` forces trace regeneration).  The original from-scratch
production logs are preserved and staged: `evidence/logs/production_full_replay.log`
(2000/2000 exact; `SUMMARY lat2 exact=2000/2000 all_exact=True`),
`evidence/logs/production_nano_full.log` (12/12 exact; `FINISH nano completed=12 skipped=0 failed=0`),
`evidence/logs/production_power30.log`, `production_power_paired3.log`,
`production_power_top.log`, and `evidence/logs/activity_lat2_traces_complete_summary.json`
(2000/2000 base+candidate activity traces complete, exit_code=0, outputs match golden; combined
trace SHA-256 manifests recorded).  Thus the staged evidence contains both the original
from-scratch production logs and a later end-to-end one-command verification run.

```bash
# Clean checkout: validate/install pinned environment, then verify evidence
scripts/cleanroom_bootstrap.sh check      # validate tools/inputs/final views (bootstrap installs missing pieces)
scripts/reproduce_gpu_optimization.sh verify
# Full chain after bootstrap: scripts/cleanroom_bootstrap.sh all

# Optional full RTL/ablation rebuild (device software variants)
scripts/reproduce_gpu_optimization.sh full

# Official latency-2 chain from the frozen inputs/final views (see script for every command)
scripts/reproduce_gpu_optimization.sh official
```

The individual official steps executed by the script (all commands run from the workspace root)
are:

```bash
# 1. Full-chip 10 ns STA on the final top + q0..q3 views (24 bound input hashes)
python3 scripts/run_student_mini_gpu_fullchip_sta.py \
  --top work/runs/0bd83ac5a5f70e1306ddd7d01a3c11959801083c2fc5115b6f9e8c4e245a1905/completion.json \
  --blocks work/runs/d451f828f1b9c90801d9722a53eb3855a4eda0e236433f8c33dda3e16661818f/completion.json \
           work/runs/1917caf721293cfc049bed7f9ab9b0adfe22cda3521a6a4afd4cd2c63befd0fa/completion.json \
           work/runs/8a51a85eff141b9e290d8775ce2aba40466b16c6153a25b7c661b1725e071fe7/completion.json \
           work/runs/3050f1ae9b32d77f8e353dc5dc5d0d299c11a7252f36f44cef8e9c7888993b33/completion.json \
  --sram-libs work/macros/out/*/*_TT_1p8V_25C.lib

# 2. Compile official latency-2 final-view gate program and compact replay engines
python3 scripts/compile_planA_gate_sim.py --top work/runs/0bd83ac5a5f70e1306ddd7d01a3c11959801083c2fc5115b6f9e8c4e245a1905/completion.json \
  --blocks work/runs/d451f828f1b9c90801d9722a53eb3855a4eda0e236433f8c33dda3e16661818f/completion.json \
           work/runs/1917caf721293cfc049bed7f9ab9b0adfe22cda3521a6a4afd4cd2c63befd0fa/completion.json \
           work/runs/8a51a85eff141b9e290d8775ce2aba40466b16c6153a25b7c661b1725e071fe7/completion.json \
           work/runs/3050f1ae9b32d77f8e353dc5dc5d0d299c11a7252f36f44cef8e9c7888993b33/completion.json \
  --out /mnt/e/planA_gate_lat2_full/program
g++ -O3 -march=native -std=c++17 -o /mnt/e/planA_gate_lat2_full/gatesim_fast2 scripts/gatesim_fast2.cpp
g++ -O3 -march=native -std=c++17 -o /mnt/e/planA_gate_lat2_full/gatesim_fast3 scripts/gatesim_fast.cpp

# 3. Activity RTL port traces, full 1000x2 gate replay, Nano traces and 12-question replay
python3 scripts/run_activity_lat2.py --which base --ordinals $(seq 0 999) --workers 8
python3 scripts/run_activity_lat2.py --which cand --ordinals $(seq 0 999) --workers 8
python3 scripts/run_full_fast_replays.py --workers 16 --skip-nano
python3 scripts/run_nano_activity_traces.py cand 2
python3 scripts/run_nano_fixed_replays.py --workers 12

# 4. Official latency-2 SAIF power (30 candidate + paired3 blocks, top/glue) and evidence refresh
python3 scripts/run_lat2_power30.py --replays /mnt/e/planA_gate_lat2_full/replays \
  --out /mnt/e/planA_gate_lat2_full/power30 --whiches cand
python3 scripts/run_lat2_power30.py --replays /mnt/e/planA_gate_lat2_full/replays \
  --out /mnt/e/planA_gate_lat2_full/power_paired3 --whiches base cand --ordinals 0 330 660
python3 scripts/run_lat2_top_power.py --out /mnt/e/planA_gate_lat2_full/power_top
python3 scripts/verify_full_results.py
python3 scripts/finalize_official_evidence.py
python3 scripts/gpu_power_handcalc.py
python3 scripts/gpu_handcalc_q2.py
scripts/run_q2_delay_probe.sh
python3 scripts/gpu_elmore_q2.py
python3 scripts/analyze_format_config_transfer.py
python3 scripts/analyze_c2_bottleneck.py
python3 scripts/build_gpu_cost_tradeoff.py
python3 scripts/build_gpu_optimization_evidence.py
python3 scripts/verify_gpu_deliverables.py
```

Physical final views are produced by the locked ORFS/OpenROAD flow with the official latency-2
raw-boundary + `gpu_fault_physical_top.sv`; each final `evidence/official_latency2_evidence/completions/{top,q0,q1,q2,q3}.json`
records the exact `make ... DESIGN_CONFIG=... FLOW_VARIANT=... finish` command and 24-hash
bindings, and `scripts/run_student_mini_platform_physical.py` with the per-run configs
(`work/planA_flat/top-config-wide/config.mk`, `work/planA_flat/blocks_fault/{q0_LL,q1_LR,q2_UL,q3_UR}/config.mk`,
and the exact command recorded in each `evidence/official_latency2_evidence/completions/{top,q0,q1,q2,q3}.json`) are the entry points.  Nano
activity RTL builds live under
`inputs/sources/build/student-mini/gpu-activity-rtl/{387fb407...,03fa0d72...}` and can be rebuilt
with `scripts/build_activity_rtl.sh` against the frozen boundary and device source.  The optional
non-frozen open-question runs are reproducible with
`python3 scripts/run_open_question_gpu.py --question 根号5 --name root5 --out work/optimization/nano_open_questions/root5`
and `python3 scripts/run_open_question_gpu.py --question '明天天气怎么样？' --name tomorrow_weather --out work/optimization/nano_open_questions/tomorrow_weather`.
Every per-record board record JSON stores ordinal, case_id, operator, seed, input_sha256,
counter class, status/output bits/selected/primitive, instructions, cycles, raw log SHA-256 and
gzip log SHA-256; Nano records store seed=null with training_seed=1 and a seed_note,
input_sha256/input_image_sha256, binary/log SHA-256 and token-state SHA-256;
`evidence/ablation_full_summary/ablation.jsonl` and `evidence/raw/ablation_summary/ablation.jsonl`
rows store seed and input_sha256; `evidence/official_latency2_evidence/gate/replay_full_verified_summary.json`
rows store seed and input_sha256. All measured hashes are indexed in `evidence/evidence.json`
(staged copy `evidence/evidence.json`) and in `evidence_manifest.json`.

## 2. Correctness: RTL and Nano evidence (A2, A3)

### 2.1 RTL boards (pre- and post-optimization RTL)

The two boards use the same pinned RTL simulator/runtime build, same frozen
`inputs.bin`, one case per process (one launch), counter class 0 and
`VORTEX_PROFILING=0`.  Both boards compare status, output bits, selected token
IDs and primitive value against `data/records/gpu.jsonl`.

- Baseline rebuilt RTL (`evidence/raw/board_baseline/records/*.json`):
  **1000/1000 complete** with exact golden output/status/selection/primitive
  (see `summary_full/summary.json`).
- Optimized RTL (`evidence/raw/board_candidate_p3fast/records/*.json`):
  **1000/1000 complete** with exact golden output/status/selection/primitive.
  **Canonical bus-error status mapping:** for the 30 `dma-error` records
  (P1/P2/P3-MINI-30, ordinals 290–299/620–629/950–959) the kernel emits the
  status-6 “unavailable witness” marker while the mapped fault adapter latches
  `STUDENT_GPU_DEVICE_STATUS fault=1` in the device status register (DCR 0xFFF);
  following the canonical platform-RTL assembler (`run_student_mini_gpu_platform_rtl.py`),
  `scripts/run_gpu_board.py` maps status 6 + fault=1 to `BUS_ERROR`, and the raw
  board records retain `status_code=6`, `device_fault=1`, `actual_status=BUS_ERROR`.
  `scripts/repair_gpu_board_status.py` re-derived these fields idempotently from
  the existing raw logs without modifying any log or rerunning RTL. Thus both
  boards are **1000/1000 exact including the 30 BUS_ERROR records**.
  A first run had five transient simulator process failures (`exit -11`, no
  result record) at ordinals 19, 276, 453, 613, 736; those five cases were
  rerun with the same binary/command and all five passed (records verified).
- The baseline first full run had four transient simulator process failures
  (`exit -11`, no result) at ordinals 123, 410, 476, 742; those four were
  removed and rerun with the same binary/command and all four passed, leaving
  1000/1000 complete baseline records.
- The protocol cases MINI-31/32/33 are included in the 1000-record boards and
  pass in both classes.  A2.4 also reruns the dedicated 90-record protocol set
  (30 backpressure MINI-31 + 30 response-hold MINI-32 + 30 reset-recovery
  MINI-33, ordinals 300–329/630–659/960–989) at all four places:
  baseline RTL and candidate RTL 90/90 across counter classes 0/4/7 (270 runs
  per location), and baseline/candidate routed netlists 90/90 exact via the
  real protocol bridge RTL traces (`bp_prob/hold/reset`) replayed cycle-exact
  on the official latency-2 routed top + q0..q3 program with `gatesim_fast3`
  (baseline 18,928,700 checked cycles, candidate 12,863,513 checked cycles,
  0 mismatched cycles, 0 races, 0 stability violations, `held_rsp_cycles =
  hold × responses`, reset reissue counters and golden-bit-exact outputs).
  Evidence: `report/measurements/a24_gpu_protocol_qualification.json` and
  `report/logs/gpu_protocol_a24/`.

**Four-place requirement (A2):**

| place | status | measured result |
|---|---|---|
| pre-optimization RTL | **PASS** | 1000/1000 bit-exact (local rebuilt baseline board) |
| pre-optimization routed netlist | **PASS** | baseline 1000/1000 exact on official latency-2 final views (`gatesim_fast2`, full replay) |
| post-optimization RTL | **PASS** | 1000/1000 bit-exact (candidate board) |
| post-optimization routed netlist | **PASS** | candidate 1000/1000 exact on official latency-2 final views (`gatesim_fast2`, full replay) |

The candidate is device software only; baseline and candidate share the same official latency-2
final routed netlist/DEF/SPEF/SDC.  The complete post-route gate-level replay on those final
views is **baseline 1000/1000 + candidate 1000/1000 = 2000/2000 exact** with `mismatched_cycles=0`
and `races=0` (total cycles 284,412,526; checked cycles 284,396,526; baseline 167,784,943 +
candidate 116,627,583).  All 2000 source traces are `complete=true, exit_code=0`, all 2000 output
bits match golden, all 2000 port-adaptation checks (six `[0:1]→[1:0]` memory handshake swaps, no
stripped ports) pass, all 2000 source-trace SHA-256 checks pass (2,110,273,917 bytes hashed), and
the canonical result status (re-read from the same SHA-bound raw board log device-status bits)
matches golden for **2000/2000** rows (`status_matches_golden=true`, including the 30 `BUS_ERROR`
rows with `device_fault=1`; `all_status_match_golden=true` in `replay_full_verified_summary.json`).
The compact engine `gatesim_fast2` was cross-validated field-for-field against the reference
`gatesim` engine on all 33/33 canonical official latency-2 sample replays (3,451,768 cycles;
`failures=0`).  Verified summary:
`evidence/official_latency2_evidence/gate/replay_full_verified_summary.json`; full
details in §3.5 and the top official section.  Thus A2's four-place evidence is complete.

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
RTL simulator (`evidence/raw/nano_rtl_baseline/`,
`nano_rtl_candidate/`; summary `evidence/nano_rtl_summary.json`).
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

**Gate-level Nano replay (official latency-2 final views).**  All 12 frozen
questions were replayed at gate level on the official latency-2 final views
with `gatesim_fast3` (the read-before-write macro-conflict scheduling fix,
validated field-for-field against the reference engine on 33/33 canonical
samples): q00..q11 all exact, `mismatched_cycles=0`, `races=0`, cumulative
cycles **95,290,216**, checked cycles **95,290,120**; all 12 RTL logs contain
`STUDENT_NATIVE_GPU_COMPLETE` and their tokens match `nano_rtl_summary.json`
12/12.  Verified summary:
`evidence/official_latency2_evidence/nano/nano_verified_summary.json`.
Therefore A3.5 real execution is satisfied at both RTL (12/12 exact) and
post-route gate level (12/12 exact).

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
`STUDENT_NATIVE_GPU_COMPLETE count=4 p1=1 p2=3 p3=18` (raw logs
`evidence/raw/nano_timing/{baseline,candidate}_q00_rtl.log` and JSON summary
`evidence/nano_rtl_q00_summary.json`).  Instrumentation adds only the
timestamp fields/CSR reads and changes layout slightly: in SimX it gives
baseline 6,665,433 cycles / 670,027 instr and candidate 4,756,333 / 475,703 vs
the uninstrumented table above 6,688,203 / 672,329 and 4,754,696 / 475,463;
both RTL runs use the identical instrumentation, so the RTL ratio is matched,
while the 12-question table above remains the uninstrumented reference.
Instrumentation overhead is disclosed rather than hidden; the first-token/
per-token split is available only with the timestamped build.

**Open question / honesty / model explanation (A3.2, A3.3, A3.4).**  The
1-layer, **11,344-parameter** INT8 PTQ NanoChat model was trained on CPU seed 1
and its 256-token vocabulary/context-32 architecture has no factual knowledge
base; the frozen questions exercise greeting/identity/weather-fallback/
arithmetic patterns (meta: 1 layer, hidden 16, heads 1, experts 2+1 shared,
vocab 256, context 32, max generated tokens 12; see `SPEC.json` and
`work/nano-gpu-summary.json`).  Its responses are token patterns learned from
the training distribution, not retrieved facts; the 12 frozen token streams
and logits are preserved in the Nano records.  To test a problem outside the
frozen 12 questions, a derived input-only image was built from the frozen q00
image without changing image size/layout (1,066,432 bytes; only `user.utf8`
and `prompt.tokens.u32` patched) for the non-frozen open question「根号5」 and
executed on the candidate GPU RTL build via `scripts/run_open_question_gpu.py`
(`evidence/nano_open_questions/root5/`):
  - 输入镜像与 prompt：`image.bin`（SHA-256 `ba953cd286ce0d9001a50a4b30e2f9564b6298384f962e17e5926e161ce3e656`），`manifest.json` 记录 question=`根号5`、prompt tokens `[1, 2, 5, 5, 5, 3]`、base q00 image SHA-256 与派生说明；不含任何 golden 输出。
  - host Reference（同一 PTQ 模型/权重，CPU 纯输入推理）预测 tokens `[67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]`、解码文本 `我无法获知实时天气。`（该模型没有天气知识，按训练分布输出 fallback 模式；不是实时天气查询）。
  - 实测结果（candidate GPU RTL，非 frozen 问题）：`complete=true`、`returncode=-11`、实际墙钟 `517.8 s`、tokens `[67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]`（与 host reference 预测逐 token 一致）、解码文本 `我无法获知实时天气。`（功能输出完整：日志含 `STUDENT_NATIVE_GPU_COMPLETE`、`STUDENT_NATIVE_GPU status=0`、11 条 token 与 PERF；进程随后在 CHIP uninitialize 阶段以 signal 11/returncode -11 退出；两次独立运行输出与 token state 完全一致，原始日志保留）；prompt tokens `[1, 2, 5, 5, 5, 3]`；image SHA-256 `ba953cd286ce0d9001a50a4b30e2f9564b6298384f962e17e5926e161ce3e656`；run.log SHA-256 `f9f6db6d3fe31c8a7d78622b2e582a7ee8a668b779d5b9c3cd185dc0e76feca2`；`token_lines_count=11`，`token_line_sha256=48eff49bf4569d99a7ec44bfbbb6e8428b709e932282f635854d8f37a9cf6bcc`；complete line `STUDENT_NATIVE_GPU_COMPLETE count=11 p1=1 p2=10 p3=32`；status/perf line `STUDENT_NATIVE_GPU status=0 count=11` / `PERF: instrs=1052352, cycles=10544841, IPC=0.100`。
  - 证据文件：`evidence/nano_open_questions/root5/record.json`、`manifest.json`、`run.log`、`image.bin`；原始日志与 SHA-256 均在 record 中记录。**为何回答成天气 fallback**：该模型只有 1 层、hidden 16、11,344 个参数，tokenizer 的 106 个字符词表中没有「根」「号」「5」，三个字符全部映射为 `UNK=5`（prompt tokens `[1,2,5,5,5,3]`）；训练分布只包含问候、身份、天气 fallback、简单算术四类模板，因此对全 UNK 输入落入已学会的天气 fallback 句 `我无法获知实时天气。`。这不是对 sqrt(5) 的数值回答，也没有编造任何事实或实时天气（A3.3），而是 11k 参数模式模型的诚实能力边界展示（A3.4）；真正的数值/开放推理需要更大词表与知识/算术训练，不在该冻结小模型能力范围内。
  - 补充开放问题「明天天气怎么样？」：从冻结 q06 输入镜像按相同大小/layout 派生（1,066,432 bytes，仅 patch user/prompt 段），prompt tokens `[1, 2, 72, 51, 51, 82, 63, 14, 80, 111, 3]`；candidate GPU RTL 实测 `complete=true`、`output_complete=true`、`returncode=-11`（已输出 `STUDENT_NATIVE_GPU_COMPLETE count=11 p1=1 p2=10 p3=42`、`STUDENT_NATIVE_GPU status=0 count=11`、11 条 token 与 `PERF: instrs=1328427, cycles=13357523, IPC=0.099`；-11 发生在随后 CHIP uninitialize teardown，已如实披露）、实际墙钟 `596.1 s`、tokens `[67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]`、解码文本 `我无法获知实时天气。`；image SHA-256 `cfbb3a3856fa99a05531eac51206f016c09af112e6018265b67d9009cdedd8ea`，run.log SHA-256 `3f5eeed7317f353b6dc810989a27960962078d3fd59ef8ea76cd07c20eff2263`；证据在 `evidence/nano_open_questions/tomorrow_weather/record.json`。该模型在冻结 12 题上分别输出问候/身份/天气 fallback/算术四类模板（并非一句应付全部）；对未冻结天气问题「明天天气怎么样？」如实回答无法获知实时天气（不编造实时天气事实），与「根号5」因词表缺字（根/号/5 均为 UNK）落入 fallback 的情况共同说明 1 层/11,344 参数模型只有训练分布内的模式化词表知识，能力边界之外的开放问题需要更大模型/知识训练。
  - **布线后门级复现**：用 `scripts/replay_open_question_gate.py`（`gatesim_fast3` + 官方 latency-2 final-view gate program、同一套 trace port adaptation/qualification 规则）对 `root5` 与 `tomorrow_weather` 的 RTL 端口 trace 做门级 replay，结果均 exact：root5: cycles=10548674 checked=10548666 mismatched=0 races=0 tokens_match_rtl=True; tomorrow_weather: cycles=13361364 checked=13361356 mismatched=0 races=0 tokens_match_rtl=True；`tokens_match_rtl=true`、`mismatched_cycles=0`、`races=0`。证据：`evidence/nano_open_questions/open_question_gate_summary.json`、`root5/gate_replay/{replay_record.json,gatesim.json}`、`tomorrow_weather/gate_replay/{replay_record.json,gatesim.json}`。

## 3. Physical, timing and power hand calculations (B1, B3)

### 3.1 Critical path and logical-effort check (B1.1)

**Current official latency-2 sign-off critical paths** are the q2 icache setup
path (`tag_store` macro `dout1[77]` → data_slice[5] `addr1[6]`, +0.020 ns) and
q2 icache hold path (`fbuf_data_r[60]` → data_slice[1] `din0[28]`, +0.055 ns),
with exact equations in §3.4.  The logical-effort table below is a **B1.1
method-validation check** performed on the earlier q1 dcache final ECO view
(raw report/script data preserved at the time); it is supplementary and does
not replace the current official STA equations in §3.4.  On that q1 view the
STA path starts at the q1 dcache SRAM macro output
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
are `evidence/handcalc.json` and `scripts/gpu_handcalc.py`; the
detailed q1 field report is `report/measurements/q1_endpoint_fields.rpt` (whose
per-stage cap values agree with the hand table to ~0.1%).


**Current official latency-2 q2 setup-path logical-effort check (B1.1).**  The same
stage-by-stage logical-effort procedure was repeated on the current official
latency-2 worst setup path from `official_latency2_evidence/fullchip_sta/fullchip.rpt`
(24 standard-cell stages after q2 icache tag_store macro `dout1[77]` to q2 icache
data_slice[5] macro `addr1[6]`), using the q2 final netlist/SPEF and sky130HD Liberty
(`scripts/gpu_handcalc_q2.py` → `evidence/handcalc_q2.json`; macro output pin
`addr1[6]` capacitance 0.00689 pF included in the last stage).

| stage | cell | C_out (pF) | C_in (pF) | h | g / p | STA delay (ns) | hand t_est (ns) |
|---:|---|---:|---:|---:|---:|---:|---:|
| 0 | `_566554_` nand2_1 | 0.00903 | 0.00232 | 3.89 | 1.33 / 2.00 | 0.086 | 0.122 |
| 1 | `_566565_` xor2_2 | 0.01092 | 0.00817 | 1.34 | 4.00 / 4.00 | 0.195 | 0.159 |
| 2 | `_566576_` nand2_2 | 0.00682 | 0.00443 | 1.54 | 1.33 / 2.00 | 0.076 | 0.069 |
| 3 | `_566687_` nor4_2 | 0.00894 | 0.00430 | 2.08 | 3.00 / 4.00 | 0.302 | 0.174 |
| 4 | `place31303` buf_6 | 0.01319 | 0.00462 | 2.86 | 1.00 / 2.00 | 0.159 | 0.083 |
| 5 | `_566809_` nand3_4 | 0.00948 | 0.00878 | 1.08 | 1.67 / 3.00 | 0.075 | 0.082 |
| 6 | `_566821_` o22ai_4 | 0.00791 | 0.00832 | 0.95 | 2.00 / 3.00 | 0.127 | 0.083 |
| 7 | `place29747` buf_6 | 0.03338 | 0.00462 | 7.23 | 1.00 / 2.00 | 0.161 | 0.157 |
| 8 | `_543513_` a22oi_2 | 0.01073 | 0.00426 | 2.52 | 2.00 / 2.00 | 0.096 | 0.120 |
| 9 | `_543514_` o22ai_4 | 0.02502 | 0.00832 | 3.01 | 2.00 / 3.00 | 0.223 | 0.153 |
| 10 | `place29325` buf_12 | 0.18443 | 0.00919 | 20.07 | 1.00 / 2.00 | 0.212 | 0.375 |
| 11 | `place29316` buf_12 | 0.01444 | 0.00919 | 1.57 | 1.00 / 2.00 | 0.256 | 0.061 |
| 12 | `wire42926` buf_16 | 0.17379 | 0.01364 | 12.74 | 1.00 / 2.00 | 0.129 | 0.251 |
| 13 | `place29308` buf_12 | 0.02822 | 0.00919 | 3.07 | 1.00 / 2.00 | 0.336 | 0.086 |
| 14 | `wire42924` buf_16 | 0.03490 | 0.01364 | 2.56 | 1.00 / 2.00 | 0.117 | 0.078 |
| 15 | `rebuffer43530` buf_16 | 0.26579 | 0.01364 | 19.49 | 1.00 / 2.00 | 0.250 | 0.365 |
| 16 | `wire39315` buf_16 | 0.19619 | 0.01364 | 14.38 | 1.00 / 2.00 | 0.319 | 0.279 |
| 17 | `place29307` buf_16 | 0.25371 | 0.01364 | 18.60 | 1.00 / 2.00 | 0.270 | 0.350 |
| 18 | `wire39310` buf_16 | 0.02465 | 0.01364 | 1.81 | 1.00 / 2.00 | 0.306 | 0.065 |
| 19 | `wire42915` buf_16 | 0.18827 | 0.01364 | 13.80 | 1.00 / 2.00 | 0.145 | 0.269 |
| 20 | `rebuffer43532` buf_16 | 0.11756 | 0.01364 | 8.62 | 1.00 / 2.00 | 0.369 | 0.181 |
| 21 | `place29303` buf_6 | 0.01426 | 0.00462 | 3.09 | 1.00 / 2.00 | 0.175 | 0.086 |
| 22 | `wire39302` buf_16 | 0.14204 | 0.01364 | 10.41 | 1.00 / 2.00 | 0.170 | 0.211 |
| 23 | `rebuffer43535` buf_8 | 0.12055 | 0.00701 | 17.20 | 1.00 / 2.00 | 0.201 | 0.326 |

Total STA stage sum **4.755 ns** + endpoint wire **0.074 ns**
= **4.829 ns** (report `15.487−10.660 = 4.827 ns`,
2 ps rounding), versus hand logical-effort sum **4.183 ns**
(difference **-0.646 ns,
-13.4%**).  Largest
per-stage misses (stage 13 place29308 (buf_12) hand 0.086 vs STA 0.336 ns (-0.250); stage 18 wire39310 (buf_16) hand 0.065 vs STA 0.306 ns (-0.241); stage 11 place29316 (buf_12) hand 0.061 vs STA 0.256 ns (-0.195); stage 20 rebuffer43532 (buf_16) hand 0.181 vs STA 0.369 ns (-0.188)): static logical effort uses lumped C_out/C_in and textbook
g/p without slew, fanout-tree RC shielding, or compound-cell intrinsic terms, which
is exactly why the per-stage table (not the total alone) is reported.  The earlier
q1 table above remains as a second (historical-view) method check.

### 3.2 Long-wire Elmore check (B1.2)

**B1.2 method-validation check on the earlier q1 ECO view** (supplementary to
the current official q2 STA path).  For the q1 critical macro output net
`macro_rdata[27]` (SPEF token `*51188`,
total extracted capacitance **0.0829164 pF**), the SPEF RC tree was reduced
along the critical path `macro/dout1[27] -> wire39627/A`.  The 10 series
resistors sum to 554.79 ohm; the hand Elmore formula
`T_E = sum_i R_i * C_downstream(i)` (assigning coupling capacitors to the path
nodes they touch, half to each path node for path-to-path coupling) gives
**25.85 ps**.

OpenSTA on the same q1 routed netlist + SPEF (`scripts/q1_delay_probe.tcl`,
`evidence/raw/q1_delay_probe.log`, q1 block `report_arrival`) gives
falling arrival 8.202682 ns at `u_macro/dout1[27]` and 8.229443 ns at
`wire39627/A`: extracted net delay **26.761 ps**.  Difference: -0.915 ps
(-3.42%).  The small underestimate is expected because Elmore is a
first-moment estimate and the SPEF network has distributed coupling and
multiple non-path branches; the exact path terms are in
`evidence/elmore_macro_rdata27.json`.


**Current official latency-2 q2 output-net Elmore check (B1.2).**  On the same q2
setup path, the final single-sink net `net43212` (driver `rebuffer43535/X` → macro
`addr1[6]`; SPEF total cap **0.113662 pF**, 7 path resistors
summing **805.2 ohm**, 8 path nodes) gives hand Elmore
`T_E = Σ R_i·C_downstream(i) = 73.820 ps` (`scripts/gpu_elmore_q2.py` →
`evidence/elmore_q2_net43212.json`).  OpenSTA on the q2 final view
(`scripts/q2_delay_probe.tcl` → `report/measurements/q2_net_endpoint_fields.rpt`) gives
driver arrival 12.8900 ns → load arrival 12.9636 ns =
**73.600 ps** (full-chip report endpoint wire 0.074 ns), difference
**+0.220 ps (+0.30%)**.  Contrast with q1 `macro_rdata[27]`
(-3.42%): the q2 net is a simple single-sink chain where first-moment Elmore matches
extracted delay to 0.3%; the q1 net's distributed branches/coupling caused the larger
underestimate.  Both raw calculations are kept for B1.2 and C.4.

### 3.3 Power hand calculation and SAIF toggle rate (B1.3, B1.4)

The condition is tt 25 C, 1.8 V, 10 ns clock (`f = 100 MHz`).  Summing the
`--match clk` SPEF capacitance on the five official latency-2 final physical
views (`scripts/spef_cap_stats.py --match clk`) gives:

| view | clock wire cap (pF) |
|---|---:|
| top | 0.907118733 |
| q0_LL | 96.980652670 |
| q1_LR | 87.624668450 |
| q2_UL | 72.716226670 |
| q3_UR | 65.047251030 |
| **total** | **323.275917553** |

The official latency-2 paired3 `p1-seed01` base SAIF
(`/mnt/e/planA_gate_lat2_full/power_paired3/saif/base/0000/q0.saif.gz`) runs
for 991,100,000 ps = 99,110 clock cycles at 10 ns; the clock net `clk_i`
has `TC = 198,220` transitions = 99,110 rising edges, so the switching
activity for the αCV²f formula is `α = 99,110/99,110 = 1.0` rising transition
per cycle.  Hand wire-only clock switching power is:

`P_wire = α C V² f = 1.0 * 323.275917553 pF * (1.8 V)² * 100 MHz = 104.741397 mW`.

The official latency-2 final-view OpenROAD `report_power` numbers for the same
base `p1-seed01` paired3 full-chip view give Clock switching **226.275569 mW**,
Clock internal **288.161398 mW**, Clock total **514.437176 mW**, and total chip
**1004.922649 mW** (Clock components are identical across all 30 candidate and
3 base official views because the clock tree/frequency is unchanged; the
30-candidate full-chip average is 1005.437686 mW and paired3 base average
1005.130883 mW).  The switching-only effective load is
`C_eff = 226.275569 mW / ((1.8 V)² * 100 MHz) = 698.381387 pF`; the difference
**375.105469 pF** is cell input-pin/output capacitance and internal switching
not present in the SPEF wire-cap sum.  The **2.1603x** ratio between OpenROAD
Clock switching and the wire-only hand power (hand value is 46.29% of measured
Clock switching, i.e. 53.71% lower), and the 288.161398 mW Clock internal
component (short-circuit/inside-cell power, not captured by αCV²f), quantify
the hand-model deviation; Clock total is 51.19% of the 1004.922649 mW sample.
All values above are rebuilt in `scripts/gpu_power_handcalc.py` →
`evidence/power_handcalc.json` from the official latency-2 SPEF /
power JSONs.  The 30-candidate and paired3 full-chip power/energy results are
detailed in §3.5.

### 3.4 Timing equations, conditions and correctness standard (B3)

**Official latency-2 setup check (worst setup path in
`official_latency2_evidence/fullchip_sta/fullchip.rpt`)** — startpoint q2
icache `tag_store` macro (`vortex_dp_80x64_w4.u_macro`) `dout1[77]`, endpoint q2
icache `data_slice[5]` macro (`vortex_sp_32x256_w1.u_macro`) `addr1[6]`,
falling-edge launch to next rising-edge capture:

- Launch: falling core clock edge 5.000 ns + propagated launch clock insertion
  to macro `clk1` 5.320 ns (arrival 10.320 ns) + macro clk1→dout1[77] 0.340 ns
  (10.660 ns) + data logic+wire 4.827 ns => **data arrival 15.487 ns**.
- Capture: next rising core clock edge 10.000 ns + propagated capture clock
  insertion to endpoint macro `clk1` 5.610 ns (arrival 15.610 ns) + clock
  reconvergence pessimism 0.000 ns − library setup time 0.103 ns =>
  **required 15.507 ns**.
- **Setup slack = 15.507 − 15.487 = +0.020 ns (MET)**; TNS = 0.000 ns.

**Official latency-2 hold check (worst hold path in the same report)** —
startpoint q2 icache `fbuf_data_r[60]$_DFFE_PP_`, endpoint q2 icache
`data_slice[1]` macro `din0[28]`, rising-edge launch to same-edge capture:

- Launch: clock edge 0.000 ns + propagated clock insertion to startpoint CLK
  5.265 ns + clk→Q 0.312 ns (5.577 ns) + data path 0.541 + 0.210 + 0.018 =
  0.769 ns => **data arrival 6.346 ns**.
- Capture: clock edge 0.000 ns + propagated capture clock insertion to endpoint
  macro `clk0` 6.346 ns + clock reconvergence pessimism 0.000 ns − library hold
  time 0.056 ns => **required 6.290 ns**.
- **Hold slack = 6.346 − 6.290 = +0.056 ns by displayed 3-decimal values; the unrounded STA values give +0.055 ns (MET, `fullchip.rpt` slack line)**; TNS = 0.000 ns.

All paths are timed through the final top + four official latency-2 block
netlists with their final SPEFs, propagated clocks, tt 25 C 1.8 V sky130HD,
10 ns period, and the restored virtual IO clock latency (`set_clock_latency 4.5`
on `io_clock`) in `fullchip_fixed.sdc`.  Completion status is
`GPU_FULLCHIP_SIGNOFF_PASS` with 24 bound-input SHA-256 checks unchanged; no
black boxes were reported.  Correctness standard: `data/records/gpu.jsonl`
golden records (derived from the frozen RTL oracle/golden vectors) are the
reference; each measured record is compared bit-for-bit on all output BF16
words, status, selected token IDs and primitive value, plus full Nano
token/hidden/logit lines and SHA-256 state hashes.  Any bit mismatch would fail
the record; all 1000 candidate and baseline RTL records matched exactly, and the
full 1000×2 gate replay + 12/12 Nano gate replay matched with zero mismatched
cycles.

### 3.5 Official latency-2 gate-level replay, power and historical diagnostics (B1.3, B1.4, D5)

The complete official latency-2 gate-level and power evidence is summarized in
the top official section and stored under
`evidence/official_latency2_evidence/`:

- **Gate program**: final top + q0..q3 official latency-2 views compile to
  `nets=767157, elements=658708, flops=105416, macros=37, undriven_nets=0`
  (`official_latency2_evidence/gate/program_summary.json`).
- **Engine equivalence**: both compact engines (`gatesim_fast2`, and
  `gatesim_fast3` with read-before-write macro conflict scheduling) reproduce
  the reference `gatesim` engine field-for-field on all 33/33 canonical official
  latency-2 sample replays (3,451,768 cycles; cycles/checked/mismatched/races/
  conflicts/windows/macro reads/writes all agree; `failures=0`).
- **Full 1000×2 gate replay** (`gatesim_fast2`): baseline 1000/1000 + candidate
  1000/1000 = **2000/2000 exact**, `mismatched_cycles=0`, `races=0`, total cycles
  284,412,526 (base 167,784,943 + cand 116,627,583), checked cycles 284,396,526;
  2000/2000 source traces complete, output bits match golden, six memory
  handshake port swaps/no stripped ports verified, source-trace SHA-256 verified
  (2,110,273,917 bytes hashed).  Verified summary:
  `official_latency2_evidence/gate/replay_full_verified_summary.json`
  (`all_exact=true, error_count=0`).
- **Gate-level Nano 12/12** (`gatesim_fast3`): q00..q11 all exact,
  `mismatched_cycles=0`, `races=0`, total cycles 95,290,216, checked cycles
  95,290,120; 12/12 RTL sessions complete and tokens match
  `nano_rtl_summary.json`; `official_latency2_evidence/nano/nano_verified_summary.json`
  (`all_exact=true, error_count=0`).
- **Power** (official latency-2 final views, OpenROAD `report_power` + exact
  gatesim SAIF, no activity estimation):
  - 30 candidate workloads: q0..q3 blocks average **1004.229098 mW** / total
    energy **30.611542 mJ**; top-level/glue average **1.208588 mW** / total
    energy **0.036841 mJ** (0.1202% of full-chip); full-chip average
    **1005.437686 mW** / total energy **30.648382 mJ**.
  - Annotations: 30×4 block views contain 1,471,680 unannotated pins, all
    physical-only `ANTENNA_*` diodes (non-antenna 0; annotation 96.345%–97.713%);
    top views (33 workloads including paired3 base) contain 3,003 unannotated
    pins, all `ANTENNA_*` diodes (non-antenna 0; min annotation 99.5703%).
  - Paired seed-01 full-chip comparison (ordinals 0/330/660):

| workload | base full-chip (mW) | cand full-chip (mW) | power delta | base energy (mJ) | cand energy (mJ) | energy delta |
|---|---:|---:|---:|---:|---:|---:|
| p1-seed01 (0) | 1004.922646 | 1004.736739 | -0.018% | 0.995979 | 0.978543 | -1.751% |
| p2-seed01 (330) | 1005.108778 | 1004.918730 | -0.019% | 1.068762 | 1.051527 | -1.613% |
| p3-seed01 (660) | 1005.361227 | 1006.624709 | +0.126% | 1.988745 | 1.030381 | -48.189% |
| **paired3 aggregate** | **1005.130883** | **1005.426726** | **+0.029%** | **4.053486** | **3.060451** | **-24.498%** |

  Equal-weight mean per-workload energy delta is **-17.184%** (range
  -48.189% to -1.613%); near-constant average power confirms the energy saving
  comes from shorter execution windows.  Full summary:
  `official_latency2_evidence/power/power_fullchip_summary.json` (`all_exact=true, error_count=0`).
- **Disclosures / boundaries**: power is measured for 30 candidate workloads and
  3 paired seed-01 base/candidate workloads, not all 1000; OpenRAM SRAM
  `internal_power` is excluded because the library model is invalid (macro
  leakage and pin capacitance retained); compact engines omit SAIF/toggle
  counters; `gatesim_fast3`'s scheduling fix only affects same-macro
  same-address same-edge conflict reads needed by Nano traces and was validated
  on all 33 canonical samples.
- **Historical diagnostics (superseded)**: the earlier 2026-12-15 latency-3
  boundary reconstruction, old top-port-buffer defect and old ECO-view sample
  results are archived in `work/optimization/GATE_REPLAY_ROOT_CAUSE.md`,
  `SIGNOFF_HISTORY.md` and `STATUS_HISTORY.md`; they are not used for any
  current sign-off claim.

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
  on the same official latency-2 local board (same output bits; see §4.4).

### 4.2 Prediction vs measurement and alternatives (B2.1-B2.3)

Prediction was derived from baseline-only instruction counts and the observed
~9.8 cycles/instruction slope (the same analytical model was used before
building the split variants; no standalone timestamped prediction file was
preserved, so this chronology is disclosed).  Fast-RNE predicted 97.5k vs
measured 98,238 cycles (+0.8%, earlier fast-RNE-only variant `build/fast_rne`,
log `work/optimization/build/fast_rne/run-660-c0.log`; this is distinct from the
final combined candidate P3-MINI-01 99,007 cycles / 9,040 instructions in the
published 1000-record board, which adds P3 route-zero and rebuilt-object layout):
the small miss comes from a slightly changed instruction mix/cache behavior and
the fixed command startup term; route-zero predicted near the ~25k startup floor
vs measured 28,084 cycles because the row still performs descriptor/validation,
16-word output writes and primitive handling.  Measured comparisons are in the 52-record matched ablation
(`evidence/raw/ablation_summary/summary.json` and
`evidence/raw/ablation_summary/cost_tradeoff.json`).

See `B2_PREDICTION_CHRONOLOGY.md` for the full chronology, available filesystem timestamps
of the preserved 2026-12-15 builds/logs, and the explicit no-timestamped-prereg disclosure.

**2026-12-20 prospective primary-metric selection and chronology check (no backdating).**
The original 2026-12-15 build still has no standalone pre-build primary-metric file (disclosed in
`D4_PRIMARY_METRIC.md`); a new commit-timestamped prospective selection for any future GPU Nano
rebuild/revalidation is stored at `evidence/b2_preregistration/primary_metric_prospective_20261220.md`
(P3 full-session time as primary metric, all three times required, explicitly not backdated). The
matching CPU-side prospective record is
`sources/experiments/p3-opt/candidate_nano_sw/report/measurements/primary_metric_prospective_20261220.md`
(also explicitly not backdated). Git first-add chronology and SHA-256 bindings for the CPU supplemental
preregs + GPU supplemental prereg are verified by
`sources/experiments/p3-opt/candidate_nano_sw/report/scripts/verify_preregistration_chronology.py`.

**2026-12-20 supplementary prospective preregistration (new combination, not a retroactive fix).**
The original 2026-12-15 main-change disclosure is unchanged. A new combination
`COURSE_PROMOTION_GPU_FAST_SCALE=1 + COURSE_PROMOTION_P3_ROUTE_ZERO=1` (no fast q22) was
predicted in `evidence/b2_preregistration/prereg_scale_route_20261220.md`/`.json` and
committed (`e697dcdf2f07ab01ca1add96f596c509c423714e`, 2026-12-20T03:14:00+08:00) before
building or running. Predicted cycles for ordinals 0/330/660/670/710 were
`93,827 / 101,043 / 136,609 / 245,214 / 28,200` (ranges ±300/±350/±1,000/±1,500/±400) with
predicted sample geomean 1.920185x; measured RTL cycles were
`94,151 / 101,360 / 137,872 / 247,574 / 28,065`, **5/5 exact vs golden**, all directional
predictions hold, sample geomean **1.912305x (-0.41%)**, but strict per-record ranges were
falsified on 3/5 records (0: +0.35%, 660: +0.92%, 670: +0.96%; 330: +0.31% and 710: -0.48%
inside range) due to code-layout/instruction-fetch changes (e.g. 660 instructions 13,079 vs
scale_only 12,984). Full raw evidence and verification:
`evidence/b2_preregistration/verification_scale_route_20261220.json` and
`evidence/b2_preregistration/raw/`; runner `scripts/run_b2_prereg_scale_route.py`.

**B2.3 scheme trade-off table (52-record matched subset; all 52/52 exact,
`evidence/raw/ablation_summary/cost_tradeoff.json`).**  Speed is the
geometric-mean cycle speedup on the same 52 records; area is 0 for every option
because all options are device-software-only on the unchanged routed netlist.
Only the final candidate has separate measured SAIF power; alternatives report
the equal-average-power energy proxy from measured RTL cycle ratios (clearly
labelled proxy, not measured power), and data-memory output words are unchanged
for all options by construction.  Full memory-request counters for the
alternatives were not measured (disclosed); instruction-fetch counts are
measured.

| option (defines) | exact | geomean speedup all-52 (P1 / P2 / P3 gain) | mean cycle / equal-power energy proxy | instruction count delta | area | measured power/energy | memory traffic | cost / decision |
|---|---:|---|---:|---:|---:|---|---|---|
| `scale_only` (`FAST_SCALE`) | 52/52 | **1.1773x (+17.73%)**; P1 +2.829%, P2 +4.812%, P3 +37.792% | mean cycle ratio 0.8613, proxy −13.873% | −23.991% | 0 | not separately measured; proxy only | output words unchanged; instruction fetch ≈−24% | partial fast-RNE half; contained in selected `FAST_RNE` |
| `q22_only` (`FAST_Q22`) | 52/52 | **1.0936x (+9.36%)**; P1 +0.236%, P2 +0.047%, P3 +22.211% | mean cycle ratio 0.9203, proxy −7.970% | −14.897% | 0 | not separately measured; proxy only | output words unchanged; instruction fetch ≈−15% | partial fast-RNE half; contained in selected `FAST_RNE` |
| `route_only` (`P3_ROUTE_ZERO`) | 52/52 | **1.0475x (+4.75%)**; P1 −0.015%, P2 −0.008%, P3 +11.075% | mean cycle ratio 0.9838, proxy −1.625% | −3.109% | 0 | not separately measured; proxy only | P3 still writes 16 zero BF16 words/row (output traffic unchanged); instruction fetch ≈−3% | helps only P3 `route==0` rows; tiny P1/P2 delta is run noise; selected as conditional exact specialization |
| `runtime_inline` (`RUNTIME_INLINE`) | 52/52 | **1.0015x (+0.15%)**; P1 +0.030%, P2 +0.060%, P3 +0.286% | mean cycle ratio 0.9985, proxy −0.152% | −0.239% | 0 | not separately measured; proxy only | output words unchanged; instruction fetch ≈−0.2% | below 0.3% even on P3; rejected rather than padding the headline |
| **final candidate** (`FAST_RNE` + `P3_ROUTE_ZERO`) | 52/52 | **1.3860x (+38.60%)**; P1 +2.471%, P2 +4.396%, P3 +100.215% | mean cycle ratio 0.7809, proxy −21.911% | −40.472% | 0 | **measured 30-workload full-chip avg 1005.437686 mW / 30.648382 mJ; paired3 power +0.029%, total energy −24.498%, mean −17.184%** | output words unchanged (route-zero still writes 16 words/row); instruction fetch ≈−40% | selected `GPU-P3-A1-fast-rne-route-zero`; full 1000-record RTL boards exact (+25.74% geo, P3 +86.27%), full 1000×2 gate replay 2000/2000 exact |

**Measured SAIF power/energy for alternative variants (representative latency-2 subset).**
In addition to the equal-power proxy, a directly measured block-power subset is now
available from exact reference-gatesim replays on the official latency-2 final views
(q0..q3 blocks; OpenRAM SRAM internal_power excluded; 0 mismatches/0 races; source
`evidence/variant_power/subset_power_summary.json`, staged as
`evidence/variant_power/subset_power_summary.json`):

| workload / ordinal | variant | block power (mW) | power delta vs base | energy (mJ) | energy delta vs base | cycle delta vs base |
|---|---|---:|---:|---:|---:|---:|
| P3-MINI-01 s1 / 660 | base | 1004.154 | - | 1.9864 | - | - |
| 660 | `scale_only` | 1004.419 | +0.026% | 1.4060 | -29.219% | -29.747% |
| 660 | `q22_only` | 1004.800 | +0.064% | 1.5993 | -19.486% | -19.880% |
| 660 | `runtime_inline` | 1004.213 | +0.006% | 1.9816 | -0.237% | -0.251% |
| 660 | final `cand` | 1005.416 | +0.126% | 1.0291 | -48.189% | -49.084% |
| P3-MINI-06 s1 / 710 (route==0) | base | 1004.078 | - | 3.4338 | - | - |
| 710 | `route_only` | 1001.058 | -0.301% | 0.3160 | -90.797% | -91.661% |
| 710 | final `cand` | 1001.003 | -0.306% | 0.3145 | -90.842% | -91.706% |

The measured subset confirms the trade-off story: near-constant average power with
lower energy proportional to shorter execution windows; `route_only` only helps the
route-zero row (710), while the final candidate combines both mechanisms. The 30-workload
full-chip measurement (section 4.6) remains the headline power result.

On the 52-record subset the final combined candidate speeds up P3 by +100.215%
and all records by +38.60%; the effects are non-additive (see §4.4).  On the
full 1000-record RTL board the final candidate gives +25.74% overall and +86.27%
P3.  Rejected/alternate designs are covered in the table above; the
runtime-inline change is within the cycle noise/startup floor (~0.15%) and
was rejected rather than padded into the headline.

### 4.3 Final 1000-record RTL performance result (D1)

Matched local rebuilt RTL baseline vs optimized candidate, frozen 1000-record
input image, same pinned simulator/runtime and one-case-per-process protocol
(`evidence/raw/summary_full/`; `records.json`/`board.jsonl` contain
per-record seed, input SHA-256, cycle counts, output verification and
instruction counts).  Both boards are bit-exact against golden:
**baseline 1000/1000, candidate 1000/1000**.

**Baseline object disclosure (numeric reconciliation).**  The baseline column above
is the matched local rebuilt RTL board (`evidence/raw/board_baseline/records/*.json`,
1000 records, total **164,373,973** cycles; ordinal 0 = 95,699 cycles).  The delivered
baseline records `data/records/gpu.jsonl` are a different earlier build/harness object:
total **179,371,840** cycles (ordinal 0 = 104,582 cycles); instructions match on
1000/1000 records but cycles differ on all 1000 records.  D.1 deliberately uses the
rebuilt baseline because baseline and candidate must share the same pinned local
harness.  For completeness, pairing the delivered `data/records/gpu.jsonl` cycles with
the same candidate board gives a per-record geometric mean of **1.3673x (+36.73%)**,
still above the 5% threshold; the headline 1.257410x (+25.74%) remains the matched
rebuilt-baseline result.  Machine-readable copy: `results.json`
`d1_baseline_object_note`.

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
per-record cycle ratios is 1.25741 (+25.74%).  The staged `results.json` summary exposes this checklist D.1 headline as
`summary.geometric_mean_speedup = 1.2574100119` and the secondary arithmetic mean of per-record
ratios as `summary.arithmetic_mean_speedup = 1.4032589035`; the old ambiguous `mean_speedup` key
was removed.  No record regresses more than
5%: 20 records are slightly slower (all 10 seeds of P1-MINI-18 and all 10
seeds of P2-MINI-18, scale-max rows, 0.19%-0.66% slower, max +0.661%):
candidate max speedup 12.06x, min speedup 0.99343x (P2-MINI-18 seed 10).
The wall-time `seconds` field in record JSON is only scheduling metadata and
is not used for any speedup; all ratios above are RTL PERF cycle counts.
The `summary_full/summary.json` `verify` block confirms zero baseline and zero
candidate mismatches; `records.json` holds the joined 1000-row table with
seeds and `input_sha256`.

### 4.4 Split ablation attribution (D3)

Matched 52-record subset (`evidence/raw/ablation_ordinals.txt`) run on
each split variant against the same local baseline; every variant has
52/52 exact outputs (`evidence/raw/ablation_summary/summary.json`).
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
baseline rebuilt P3-MINI-01 194,453 cycles / 18,856 instr -> final candidate
99,007 / 9,040 (the earlier fast-RNE-only spot run was 98,238 cycles, reported
separately in §4.2); baseline P3-MINI-06 338,625 / 33,448 -> candidate 28,084 /
1,990 (12.06x, all 32 output words zero as required); baseline P3-MINI-02
360,474 / 35,822 -> candidate 169,978 / 16,198.

**Full 1000-record single-define ablation (completed 2026-12-19; supersedes the 52-record
estimate for speed).**  Each of the four single-define variants was run on all 1000
matched records using the same pinned platform RTL board against the same 1000-record
baseline board (`evidence/ablation_full_summary/summary.json`, staged as
`evidence/ablation_full_summary/summary.json`; 4 transient simulator exits were removed and
rerun, final exact pass **1000/1000** for every variant, `exact_fail=[]`):

| variant | n / exact | P1 gain | P2 gain | P3 gain | all-1000 geo speedup | all-1000 gain |
|---|---:|---:|---:|---:|---:|---:|
| `scale_only` | 1000 / 1000 | +2.847% | +5.096% | +34.378% | 1.131647x | +13.165% |
| `q22_only` | 1000 / 1000 | +0.209% | +0.007% | +20.368% | 1.063845x | +6.384% |
| `route_only` | 1000 / 1000 | -0.013% | -0.005% | +7.519% | 1.024151x | +2.415% |
| `runtime_inline` | 1000 / 1000 | +0.026% | +0.055% | +0.306% | 1.001280x | +0.128% |
| final candidate | 1000 / 1000 | +2.513% | +4.694% | +86.269% | 1.257410x | +25.741% |

The full-1000 attribution matches the 52-record subset ordering (scale_only > q22_only >
route_only > runtime_inline), with final candidate inclusive; the 52-record measured
SAIF power/energy subset above remains the direct power trade-off evidence because
building gate-power traces for all 4000 alternative records is not required for B2.3/D3.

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
observation) full-session speedup **1.4031x (+40.31%)** in the instrumented
table (6,671,159→4,754,659 cycles; §2.2; uninstrumented SimX 6,688,203→4,754,696
= 1.4067x), first-token speedup **1.5068x (+50.68%)**, mean inter-token
speedup **1.3090x (+30.90%)**, exact tokens and BF16 state hash.  Full 12-question RTL reconciliation is
complete; **gate-level Nano 12/12 is PASS exact** on official latency-2 final
views (`gatesim_fast3`, read-before-write macro-conflict scheduling fix
validated 33/33 against reference; total cycles 95,290,216, checked 95,290,120,
0 mismatches/races; `official_latency2_evidence/nano/nano_verified_summary.json`),
with primary-metric selection/all-three-times consolidated in `D4_PRIMARY_METRIC.md`,
and SimX is not used as a substitute for RTL cycles.

### 4.6 Costs and side effects (D5, B4)

- **Area / hardware**: 0 change; device software only.  Baseline and candidate
  share the same official latency-2 final routed netlist/DEF/SPEF/SDC; the
  candidate defines only device source (`FAST_RNE`, `P3_ROUTE_ZERO`).
- **Power / energy (official latency-2 final views, page-level measured SAIF,
  no estimation of missing activity)**: 30 candidate workloads: q0..q3 blocks
  average **1004.229098 mW** / total energy **30.611542 mJ**; top-level/glue
  average **1.208588 mW** / total energy **0.036841 mJ** (0.1202% of full-chip);
  full-chip average **1005.437686 mW** / total energy **30.648382 mJ**.  Paired
  seed-01 workloads (ordinals 0/330/660): base full-chip average
  **1005.130883 mW** / total energy **4.053486 mJ** → candidate
  **1005.426726 mW** / total energy **3.060451 mJ**, average power **+0.029%**
  (range −0.019% .. +0.126%), total energy **−24.498%** (equal-weight mean
  **−17.184%**, range −48.189% .. −1.613%).  The earlier equal-power cycle proxy
  (−17.53% mean) is confirmed by the measured equal-weight mean (−17.184%);
  full details and annotation audit in §3.5 (all unannotated pins are physical
  `ANTENNA_*` diodes, 0 non-antenna; OpenRAM SRAM internal_power excluded,
  macro leakage/pin cap retained).  Measurement boundary: 30 candidate + 3
  paired seed-01 workloads, not all 1000.
- **Memory traffic**: output word count is unchanged for all variants
  (route-zero still writes 16 BF16 words per P3 row); instruction fetch/cache
  traffic falls roughly with instruction count (e.g., P3-MINI-01 18,856 ->
  9,040 instructions; route-zero P3-MINI-06 1,990 instructions).  Exact
  2000/2000 gate replay confirms all memory handshake port traces; separate
  full external DRAM/host memory-request counters for the candidate board were
  not measured (disclosed, not hidden).  **2026-12-20 addendum**: full-1000
  on-chip SRAM macro read/write access counters extracted from the exact
  post-route gate replay are now provided (§4.9), together with a transparent
  full-1000 energy estimate using measured per-operator full-chip average
  power x exact gate durations; these are not a new 1000-workload SAIF power
  measurement and external memory-request counters remain disclosed as not
  measured.
- **Regressions**: 20 records are slightly slower by 0.19%–0.66% (all 10
  seeds of P1-MINI-18 and P2-MINI-18, scale-max rows; max slowdown +0.661%),
  and **0 records** exceed the +5% threshold; P3 has no slower record (min
  speedup 1.00637x).  All 20 are reported in `summary_full/records.json`.
  All optimization ratios use matched local official latency-2 baseline and
  candidate RTL boards (packaged `gpu.jsonl` cycles differ systematically by
  ~8–9% due to the regenerated timing/OpenRAM build; matched local comparison
  avoids mixing cycle bases, and the full official latency-2 gate replay
  independently confirms bit-exact function on the final views).
- **Unfinished items / disclosures**: no unfinished checklist GPU item; the
  earlier latency-3/top-port-buffer HOLD items are closed by the official
  latency-2 physical rebuild and full/replay evidence in the top section.
  Disclosures: power measured on 30 candidate + 3 paired workloads (not all
  1000); OpenRAM internal_power excluded; compact replay engines omit
  SAIF/toggle counters and were validated 33/33 against the reference engine;
  full memory-request counters not measured; `gatesim_fast3` read-before-write
  scheduling applies only to same-macro same-address same-edge conflicts and
  was validated on all 33 canonical samples.

### 4.7 Model applicability, transfer and falsifiable predictions (C1, C2, C4)

**C1 — 三个算子、数值格式与 CPU/GPU 分工（及换格式/换配置的推论）。**

| 算子 | 计算路径 | 数值格式转换 | 实测瓶颈与改动 |
|---|---|---|---|
| P1 | attention QK 点积 → top-k 选择 → 在线 softmax（exp LUT）→ V 加权平均 | INT8×INT8→INT32 累加；INT32 缩放为 Q5.11；Q1.15 exp；BF16 RNE 输出 | 基线主要耗在 `gpu_round_even_u64` 的 power-of-two 移位循环与 P3 负载；P1/P2 共享 fast-RNE 后 RTL board 分别 +2.51% / +4.69% |
| P2 | 同 P1，按 1/2/4 partitions 拆分后合并部分 softmax 状态 | 同上，合并时 Q5.11/Q1.15 RNE | 同上；P2 的增益随分区合并开销占比变化（+4.69% overall，valid-OK +6.01%） |
| P3 | MoE gate/up 点积 → Q5.11 → SiLU LUT → q22→INT8 RNE → down → route 权重 → BF16 | INT32 缩放两次（gate/up 各一），Q22 到 INT8 RNE 饱和，BF16 RNE；`route==0` 在最终乘零前提前写 16 个零字 | `scale_only` 与 `q22_only` 分别关闭 fast-RNE 的两半，P3 +37.79% / +22.21%，证明移位循环占主导；`route_only` 只对 route-zero 行有效（P3 subset +11.07%） |

CPU 与 GPU 共用同一数值契约和 golden vectors：CPU 侧承担参考/训练、host 功能预检与 golden 生成（支持性证据），GPU 侧是串行单线程 per-block Vortex kernel，性能以映射 RTL 的硬件周期为准；CPU 延迟不是本次优化目标。**换格式/换配置的推论**：fast-RNE 只改变 power-of-two 分支的 RNE 实现，若把缩放/requantize 的指数分支换成非 2 的幂或已由编译器常量折叠，预测该项收益消失（对应 `scale_only`/`q22_only` 之外的分支不获收益，且 host 1000/1000 + RTL 1000/1000 + 门级 2000/2000 逐位一致验证了变换保持数值格式）；若换 1/2/4 split 配置，P2 合并开销变化但 RNE 调用次数不变，预测 P2 增益仍为正且随合并比例变化——实测 P2 board +4.69% 与 valid-OK +6.01%、P1 +2.51% 与之同向。若改用量化精度/格式（不再是 Q5.11/Q22→INT8 RNE），则 RNE 移位路径与 golden 数值契约均改变，本优化不再直接适用，需要重新验证位精确性；这是由数值契约推出的适用边界。

**C2 — 从瓶颈到预测再到实测核对。**  基线 P3-MINI-01（官方 latency-2 本地 RTL）为 18,856 条指令 / 194,453 cycles（约 9.8 cycles/instr，含 ~27.5k command startup）。fast-RNE 去掉 9,898 条展开移位循环指令，预测 194,453 − 9,898×9.8 ≈ 97.5k cycles，实测 98,238 cycles（+0.8%）；route-zero P3-MINI-06 预测回到 startup 地板 ~25k cycles + descriptor/output 少量工作，实测 28,084 cycles / 1,990 instr（12.06x，32 输出字全零）。52-record 分层消融验证：`scale_only` +17.73%、`q22_only` +9.36%、`route_only` +4.75%、`runtime_inline` +0.15%（拒绝）、最终组合 +38.60%（非可加）；全 1000 board 最终 +25.74%（P3 +86.27%）。预测偏差（fast-RNE +0.8%）来自指令 mix/cache 行为与固定 startup 项；route-zero 偏差来自该行仍须 descriptor/validation/输出写入和 primitive 处理；这些偏差已在 §4.2 对照表解释。

**C4 — 手算模型失效边界与迁移预测（可验证）。**  逻辑努力在长线负载（阶段 0 `buf_2` 驱动 0.116 pF 线，h≈69，手算 1.215 ns vs STA 0.302 ns）和 slew/select 主导路径（阶段 11 mux2i_4 0.088 vs 0.430 ns、阶段 15 mux4_2 0.433 vs 0.701 ns）上失效：前者因固定驱动强度/斜率与 lumped h 假设不符，后者因静态逻辑努力忽略 intrinsic/select 与慢输入 slew。Elmore 比 OpenSTA 抽取延时低估 3.42%，因为一阶矩忽略分布式耦合与多分支。αCV²f 用 SPEF 线电容只得到 104.741397 mW，而 OpenROAD Clock switching 为 226.275569 mW（2.1603x，缺 375.105469 pF 引脚/内部等效电容），另有 288.161398 mW Clock internal 短路/单元内部功耗；这说明手算只能用于量级/相对趋势，不能替代带寄生、引脚电容和单元功耗模型的签核报告。**迁移到其他设计/工艺的预测**：(a) 若换工艺或时钟频率，SPEF 线电容、时钟树和引脚电容改变，αCV²f 与报告比值会变，但“wire-only 低估、Clock internal 不可忽略”的方向仍成立，可用同样 `--match clk` + SAIF TC 流程在目标视图验证；(b) fast-RNE 的收益正比于 power-of-two shift-loop 指令占比，在 RNE 循环已常量折叠或算术单元更宽的平台上预测收益下降，且对 P1/P2-heavy 负载预测总增益收缩到约 +2.5%/+4.7%（与实测 P1/P2/P3 分类吻合），对 route-zero 密集 P3 负载预测 10x 级单题加速（P3-MINI-06 实测 12.06x）；(c) 硬件/功耗迁移：软件-only 改动不增加面积，在平均功耗近似不变时能量节省 = 周期缩短比例；本次配对3 实测平均功耗仅 +0.029%、总能量 −24.498%，支持该预测（若目标平台动态功耗随数据活动显著变化，需重新测 SAIF 功耗）。以上预测均可由现有 `summary_full/records.json`、`ablation_summary/`、`power_fullchip_summary.json` 按 workload/分支复核。


### 4.8 Measured format/config transfer and bottleneck closure (C.1, C.2, C.4)

**C.1/C.4 format/config prediction → measurement validation.**  The frozen
descriptor fields (32 u32 words per 1936-byte record, parsed at p16..p23) predict
which branches can benefit: fast scale RNE is active only when float
`exponent < 12` (`shift = exponent+127−139 < 0`, otherwise baseline and candidate
both take `product << shift`); q22 fast RNE is active only when the scale
significand is `0x800000` (exact power-of-two); route-zero exits only P3 rows with
`route == 0.0f`; P1/P2 never call q22.  Measured RTL boards and 52-record
ablations (`evidence/format_config_transfer.json`) confirm each
out-of-sample prediction:

| group/format | n | geomean speedup | total cycle ratio | predicted effect |
|---|---:|---:|---:|---|
| P1 scale=0.015625,exponent=-6,fast_shift_loop=yes | 240 | 1.0308x (+3.08%) | 1.0318x | fast path active (shift=-18<0), predicted positive |
| P1 scale=1.52588e-05,exponent=-16,fast_shift_loop=yes | 10 | 1.0499x (+4.99%) | 1.0498x | fast path active, longer loop (shift=-28<0), predicted larger gain |
| P1 scale=65536,exponent=16,fast_shift_loop=no | 10 | 0.9980x (-0.20%) | 0.9980x | shift>=0 path identical in baseline/candidate, predicted ~no gain (noise only) |
| P2 scale=0.015625,exponent=-6,fast_shift_loop=yes | 240 | 1.0613x (+6.13%) | 1.0630x | fast path active (shift=-18<0), predicted positive |
| P2 scale=1.52588e-05,exponent=-16,fast_shift_loop=yes | 10 | 1.0998x (+9.98%) | 1.0997x | fast path active, longer loop (shift=-28<0), predicted larger gain |
| P2 scale=65536,exponent=16,fast_shift_loop=no | 10 | 0.9942x (-0.58%) | 0.9942x | shift>=0 path identical in baseline/candidate, predicted ~no gain (noise only) |
| route_zero_rows=0/1,q22_pow2=True | 10 | 1.9667x (+96.67%) | 1.9667x | route-zero early exit applies only to route==0 rows |
| route_zero_rows=0/2,q22_pow2=True | 230 | 2.1223x (+112.23%) | 2.1223x | route-zero early exit applies only to route==0 rows |
| route_zero_rows=2/2,q22_pow2=True | 10 | 12.0496x (+1104.96%) | 12.0496x | route-zero early exit applies only to route==0 rows |
| P2 splits config | n | geomean speedup | total cycle ratio | prediction |
|---|---:|---:|---:|---|
| splits=1 | 20 | 1.0361x (+3.61%) | 1.0382x | P2 split configuration |
| splits=2 | 210 | 1.0594x (+5.94%) | 1.0591x | P2 split configuration |
| splits=4 | 30 | 1.0812x (+8.12%) | 1.0822x | P2 split configuration |

52-record ablation by operator (geomean cycle speedup, baseline vs single-define variant):

| variant | P1 (n) | P2 (n) | P3 (n) |
|---|---|---|---|
| `scale_only` | 1.0283x (n=13) | 1.0481x (n=16) | 1.3779x (n=23) |
| `q22_only` | 1.0024x (n=13) | 1.0005x (n=16) | 1.2221x (n=23) |
| `route_only` | 0.9999x (n=13) | 0.9999x (n=16) | 1.1107x (n=23) |
| `runtime_inline` | 1.0003x (n=13) | 1.0006x (n=16) | 1.0029x (n=23) |

The measured scale-exponent boundary is sharp: P1/P2 records with `scale=2^16`
(exp +16, `shift>=0`) get 0.9980x/0.9942x (no loop to remove, only layout/compile
noise), while `scale=2^-6` gets 1.0308x/1.0613x and `scale=2^-16` gets
1.0499x/1.0998x (longer runtime shift loop removed); route-zero rows jump from
2.1223x (P3 normal) to 12.0496x (2/2 zero-route rows); P2 split configs 1/2/4 all
improve (1.0361x/1.0594x/1.0812x).  `q22_only` speeds up P3 **1.2221x** while
P1/P2 stay at 1.0024x/1.0005x (noise); `route_only` affects P3 (1.1107x) and
leaves P1/P2 at 1.0000x; `scale_only` affects P1/P2/P3 (1.0283x/1.0481x/1.3779x).
All valid P3 records have q22 scale `2^-6` (significand `0x800000`); if a new
format supplies a non-power-of-two q22 significand the fast branch is skipped and
the q22-only gain is predicted to vanish (boundary prediction, not present in the
frozen 1000 records and disclosed as such).

**New controlled new-format RTL experiment (C.1 5-point validation).**  To test
the q22/scale format boundary directly rather than only on natural dataset
groups, a dedicated controlled input image was derived from the frozen
`inputs.bin` by changing only the scale floats of one representative record
(P1-MINI-01 seed1 ordinal 0, P2-MINI-01 seed1 ordinal 330, P3-MINI-01 seed1
ordinal 660), and baseline/`scale_only`/`q22_only`/`p3_fast` binaries were run
on the identical modified image (28 runs: 7 formats × 4 variants; all complete,
every variant output bit-exact with baseline status/bits/selected/primitive;
`scripts/run_format_experiment.py`, `evidence/format_experiment_results.json`).

| format (modified scale field) | baseline cycles | scale_only speedup | q22_only speedup | p3_fast (final) speedup | prediction |
|---|---:|---:|---:|---:|---|
| P3 default (q22=2^-6, gate/up=2^-6) | 194,453 | 1.4234x | 1.2481x | 1.9640x | reference |
| P3 gate/up scale 0.02 (non-power-of-two significand) | 194,027 | 1.4249x | 1.2490x | 1.9699x | scale_to_q5_11 denominator `1<<n` still power-of-two, scale gain persists; q22 unaffected — verified |
| P3 q22 scale 0.02 (non-power-of-two significand) | 215,533 | 1.3666x | 1.0007x | 1.3627x | q22 fast path skipped, q22_only gain vanishes, final drops to scale-only level — verified |
| P1 default / P1 scale 0.02 | 95,699 / 95,699 | 1.0200x / 1.0200x | 1.0010x / 1.0010x | 1.0183x / 1.0183x | scale gain persists for non-pow2 significand — verified |
| P2 default / P2 scale 0.02 | 102,922 / 102,922 | 1.0186x / 1.0186x | 1.0011x / 1.0011x | 1.0168x / 1.0168x | scale gain persists — verified |

The non-power-of-two q22 run increases baseline cycles to 215,533 (generic
division path instead of the power-of-two shift loop) and eliminates q22_only
acceleration (1.0007x); the final candidate loses the q22 contribution and lands
at 1.3627x, matching the scale-only-only prediction, while changing gate/up
significands leaves all P3 gains intact.  This directly validates the C.1
format/config transfer claim on a new input format.

**C.2 bottleneck → prediction → measured closure.**  Measured full-board totals
(`evidence/c2_bottleneck_closure.json`) show the serial single-thread
kernel bottleneck is instruction execution (≈9.7–10.3 cycles per removed
instruction), with P3 dominating cycle savings:

| operator | baseline cycles | candidate cycles | cycles saved | cycle ratio | baseline instr | candidate instr | instr saved | cycles/removed instr |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| P1 | 33,787,103 | 32,806,772 | 980,331 | 1.0299x | 3,148,963 | 3,053,523 | 95,440 | 10.27 |
| P2 | 40,234,833 | 37,999,018 | 2,235,815 | 1.0588x | 3,811,966 | 3,589,536 | 222,430 | 10.05 |
| P3 | 90,352,037 | 42,409,320 | 47,942,717 | 2.1305x | 8,910,929 | 3,978,204 | 4,932,725 | 9.72 |

The empirical command/error floor from the 230 non-OK records is **24,802–27,032 cycles** (median **25,696** baseline / 25,563 candidate),
confirming the ~25k-cycle fixed startup term used in the prediction.  On the
52-record P3 stratified subset, single-mechanism ablations attribute baseline P3
cycles as:

| P3 expression | cycles saved | % of P3 baseline cycles | instructions saved | geomean speedup |
|---|---:|---:|---:|---:|
| `scale_only` | 2,133,722 | 31.52% | 217,240 | 1.3779x |
| `q22_only` | 1,425,972 | 21.06% | 144,572 | 1.2221x |
| `route_only` | 286,130 | 4.23% | 29,847 | 1.1107x |
| `runtime_inline` | 15,946 | 0.24% | 2,898 | 1.0029x |
| `final_candidate` | 3,647,689 | 53.88% | 375,180 | 2.0022x |

Individual savings sum to 3,845,824 cycles vs final candidate 3,647,689
(overlap/non-additivity 5.15%), explained by shared
startup/output/descriptor work and interactions between removed loops.  Explicit
prediction checks: fast-RNE predicted `194,453 − 9,898×9.8 = 97,452.6` cycles vs
measured **98,238** (+0.81%, +785.4 cycles from mix/cache/startup);
route-zero predicted ~25,000-cycle startup floor + descriptor/output work vs
measured **28,084** cycles / 1,990 instructions
(+3,084 cycles, +12.3%).

**C.4 transfer/failure-boundary validation.**  Two independent Elmore nets now
bracket the hand model: q1 `macro_rdata[27]` (multi-branch distributed coupling
net) gives 25.846 ps hand vs 26.761 ps OpenSTA (-3.42%), while q2 `net43212`
(single-sink chain, 0.113662 pF) gives 73.820 ps hand vs 73.600 ps OpenSTA
(+0.30%).  Two logical-effort paths likewise bracket it: q1 historical path
4.581 vs 4.596 ns (-0.3% total, with large cancelling stage errors) and current
official q2 path 4.183 vs 4.829 ns (-13.4% total; slew/fanout/compound-cell terms
missing).  The model predicts when it should fail: first-moment Elmore is reliable
only for chain-like low-branch nets; lumped logical effort is unreliable for
high-fanout buffers and slow-slew compound cells; wire-only αCV²f misses 2.16x
clock switching plus clock-internal power.  Transfer predictions from the frozen
workload distribution are directly verified in the tables above (scale exponent,
q22 significand, route-zero rows, P2 splits, P1/P2/P3 operator mix), and the
design/process transfer predictions are stated with testable checks in §4.7.

### 4.9 Full-1000 memory macro counters and energy estimate addendum (2026-12-20)

To address the remaining D.5 measurement boundaries without fabricating a new
SAIF power run, two supplemental evidence files were generated from the
existing exact post-route gate replays (all 1000 baseline + 1000 candidate
records; generator `scripts/build_gpu_full1000_addendum.py`):

- **On-chip SRAM macro access counters (all 1000 records each side)**:
  `evidence/official_latency2_evidence/gate/memory_request_counters_full1000.json`.
  Extracted from every `evidence/raw/gate_full_replay/{base,cand}-XXXX/gatesim.json`
  `windows[0].macro_reads` / `macro_writes` arrays (37 macro instances: 16
  D-cache data, 16 I-cache data, 1 I-cache tag, 4 local-memory macros).
  Totals: baseline **206,413,331 reads / 6,458,079 writes** vs candidate
  **149,949,475 reads / 6,359,027 writes** (reads **-27.35%**, writes
  **-1.53%**). Access-width byte estimates (width inferred from macro model
  name) are included with the same caveat; these are on-chip SRAM macro port
  request counts, **not** external DRAM/host memory-request counters, which
  remain not measured and disclosed.
- **Full-1000 energy estimate (clearly labelled estimate, not new SAIF
  measurement)**: `evidence/official_latency2_evidence/power/gpu_full1000_energy_estimate.json`.
  Method: exact gate-replay window `duration_ps` for each record x measured
  official latency-2 full-chip average power for that operator (candidate:
  30-workload measured per-operator mean over seeds 01-10; baseline: measured
  paired3 base fullchip power at ordinals 0/330/660). Totals over the 1000
  records: baseline **1686.506674 mJ**, candidate **1172.625488 mJ**
  (**-30.470%** estimated energy delta). Validation of the same estimator on
  the measured candidate-30 subset reproduces the measured total
  **30.648382 mJ** to within **0.00019%** (paired3 too); the measured SAIF set
  itself remains 30 candidate + 3 paired baseline workloads, OpenRAM
  internal_power excluded, and per-workload 1000-run SAIF power was not run.
- Machine-checkable B2.1/D.4 hardening audit (2026-12-20, no backdating):
  `evidence/b2_preregistration/b2_d4_hardening_audit.json`;
  `B2_PREDICTION_CHRONOLOGY.md` and `D4_PRIMARY_METRIC.md` record the audit
  pointer and explicitly retain the original missing historical pre-build
  prediction/primary-metric preselection disclosure.

## 5. Checklist evidence map (GPU items)

| item | status | evidence in this workspace |
|---|---|---|
| A1.1 data types/numeric formats | PASS | section 1.1; `candidate/gpu-p3/student_mini.cu`, `platform_full.cu`; host + RTL boards |
| A1.2 ranges/saturation/K/splits | PASS | section 1.1; RTL boards cover all 1000 records including boundary/min/max/saturation; `summary_full/` |
| A1.3 RNE/saturation bit-exact | PASS | host verifier 1000/1000; RTL boards 1000/1000; full 1000×2 gate replay 2000/2000 exact; split ablations exact |
| A1.4 version binding | PASS | section 1.2; `evidence/evidence.json` hash map; `SIGNOFF.md` toolchain |
| A2.1 basic function | PASS | section 2.1; baseline/candidate RTL 1000/1000 exact; post-route gate replay 2000/2000 exact |
| A2.2 numeric edge | PASS | section 2.1; 1000/1000 exact both RTL and full gate replay |
| A2.3 layout/illegal input | PASS | section 2.1; baseline/candidate RTL boards 1000/1000 and full gate replay 2000/2000 exact; 30 dma-error records canonical `status 6 + device_fault=1 -> BUS_ERROR` (raw logs/records and gate summary `status_matches_golden_count=2000/2000`) |
| A2.4 protocol/recovery | PASS | section 2.1; class-0 boards 1000/1000; dedicated 90-record MINI-31/32/33 protocol set 90/90 at baseline RTL, candidate RTL, baseline routed and candidate routed (`a24_gpu_protocol_qualification.json`; routed traces replayed exact on official latency-2 program with 0 mismatches/0 races); full gate replay 2000/2000 exact |
| A3.1 12 frozen questions | PASS | section 2.2; SimX 12/12 exact; full RTL 12/12 exact; gate-level 12/12 exact; `nano_*_summary.json`; `official_latency2_evidence/nano/` |
| A3.2 open question behavior | **0/1 (off-topic)** | section 2.2: non-frozen questions 根号5 and 明天天气怎么样？ were executed and logged (`evidence/nano_open_questions/root5/record.json`, `evidence/nano_open_questions/tomorrow_weather/record.json`); root5 returned the weather template 我无法获知实时天气。 for 根号5 (off-topic/not a reasonable answer, so A3.2 = 0/1 per checklist); tomorrow_weather fallback is reasonable; A3.3 no fabrication and A3.4 explanation remain supported |
| A3.3 no fabrication | PASS | section 2.2; trained 256-token model outputs stored in logs; open question root5 record |
| A3.4 explain why | PASS in this report | section 2.2 architecture/training explanation and open-question fallback explanation |
| A3.5 real execution RTL + post-route netlist | PASS | RTL 12/12 exact + gate-level Nano 12/12 exact on official latency-2 final views (`gatesim_fast3`); open questions `root5`/`tomorrow_weather` also RTL + post-route gate replay exact; §2.2/§3.5; `official_latency2_evidence/nano/`, `nano_open_questions/open_question_gate_summary.json` |
| A4.1 environment/commands | PASS | section 1.3; `scripts/cleanroom_bootstrap.sh` (`check|bootstrap|all` pinned ORFS/OpenROAD/OpenSTA/Yosys/OpenRAM/PDK/Vortex), `scripts/reproduce_gpu_optimization.sh` (`verify`/`full`/`official`/`env`), `scripts/verify_gpu_deliverables.py`; actual run logs `evidence/logs/cleanroom_check.log` (environment check PASS) and `evidence/logs/reproduce_verify.log` (83 checks PASS + host 1000/1000 + rebuild); `SIGNOFF.md`/`STATUS.md` |
| A4.2 seeds/input hashes | PASS | golden `gpu.jsonl` seeds/input_sha256; every raw board record JSON (`evidence/raw/board_{baseline,candidate_p3fast}/records/*.json`) stores ordinal, seed and input_sha256; `evidence/raw/summary_full/records.json` 1000 rows store seed/input_sha256; Nano records and `nano_verified_summary.json` store input_sha256/input_image_sha256 plus explicit seed=null/training_seed=1 note; `evidence/official_latency2_evidence/gate/replay_full_verified_summary.json` 2000 rows and `evidence/ablation_full_summary/ablation.jsonl` rows store seed and input_sha256; open-question records store input_sha256/image_sha256 and log hashes |
| A4.3 raw evidence | PASS | per-record raw logs/records in `evidence/raw/board_*/records+logs` (2000+2000), `evidence/raw/nano_*/records+logs` (4x12), per-trace gate replay raw outputs `evidence/raw/gate_full_replay/{base,cand}-XXXX/{replay_record.json,gatesim.json,gatesim.log}` (2000 dirs), Nano gate raw outputs `evidence/raw/nano_gate_full/q00..q11/...` (12 dirs), open-question raw logs/records + gate replay records, power records, fullchip STA report/log, and SHA-256 in `evidence_manifest.json`/`evidence.json` |
| B1.1 logical effort vs STA | PASS | section 3.1 q2 current official 24-stage table + q1 historical method check; `scripts/gpu_handcalc_q2.py`, `handcalc_q2.json`, `fullchip.rpt`; §3.4 current q2 STA equations |
| B1.2 Elmore vs extracted | PASS | section 3.2 current q2 `net43212` +0.30% and q1 `macro_rdata[27]` -3.42% two-net validation; `scripts/gpu_elmore_q2.py`, `elmore_q2_net43212.json`, `q2_net_endpoint_fields.rpt` |
| B1.3 alphaCV2f power | PASS with deviation explained; official latency-2 SAIF full-chip power measured | sections 3.3/3.5; `power_handcalc.json` (official views), `official_latency2_evidence/power/` |
| B1.4 explain deviations | PASS | sections 3.1-3.5; handcalc deviations and limits explained |
| B2.1 predict first | PASS (analytical model documented; no timestamped pre-file, chronology disclosed) | section 4.2; `B2_PREDICTION_CHRONOLOGY.md` (formula, measurements, preserved artifact timestamps) |
| B2.2 verify prediction | PASS | section 4.2 and board/ablation tables |
| B2.3 compare alternatives/tradeoffs | PASS | section 4.2 full trade-off table (speed/area/power-energy/traffic/cost), measured 660/710 SAIF subset (`variant_power/subset_power_summary.json`, staged `evidence/variant_power/`) + section 4.4 full 1000 ablation; `cost_tradeoff.json` |
| B3.1 timing equations | PASS | section 3.4 latest official q2 setup/hold equations (+0.020/+0.055 ns); `official_latency2_evidence/fullchip_sta/fullchip.rpt` |
| B3.2 test conditions | PASS | sections 3.3/3.4; tt 25 C 1.8 V, 10 ns, official latency-2 SPEF/SAIF and 24 bound inputs |
| B3.3 correctness criterion | PASS | section 3.4; golden `gpu.jsonl`, bit-exact comparison on 1000×2 + Nano 12/12 gate replay |
| B4.1 one table one point | PASS | report organized by single-purpose tables |
| B4.2 units not mixed | PASS | cycles vs wall seconds explicitly separated; RTL PERF cycles used; gate replay cycles reported separately as replay totals |
| B4.3 sources/unfinished | PASS | sections 0/3.5/4.6/5 distinguish official latency-2 evidence, historical archive, and disclosures |
| C.1 principle/formats/CPU-GPU | PASS | sections 4.1/4.7/4.8 (three operators, formats, CPU-GPU split, scale-exponent/q22/route-zero/split format-config prediction verification; `format_config_transfer.json`) |
| C.2 bottleneck + measured change | PASS | sections 4.1/4.2/4.3/4.4/4.7/4.8; operator cycle/instr totals, 52-record P3 cycle attribution, startup floor and prediction-vs-measured checks; `c2_bottleneck_closure.json` |
| C.3 experimental controls | PASS | matched local RTL builds, same inputs/seeds, one-define toggles, host verifier, reference-engine validation |
| C.4 reflection/transfer | PASS | sections 3.1-3.5, 4.6, 4.7, 4.8; two-net/two-path hand-model failure boundary validation and verified design/workload transfer predictions |
| D1 operator speedup (GPU) | PASS | section 4.3 final matched 1000-record RTL table; `summary_full/summary.json` |
| D2 effective promotion (RTL + post-route) | PASS | sections 2.1/3.5; full post-route 1000×2 gate replay 2000/2000 exact + Nano gate 12/12 exact |
| D3 attribution/ablation | PASS | section 4.4 full 1000-record ablation (`ablation_full_summary/summary.json`, staged `evidence/ablation_full_summary/`) + 52-record measured subset (`ablation_summary/`, `cost_tradeoff.json`) |
| D4 Nano improvement | PASS | section 4.5 and `D4_PRIMARY_METRIC.md` (primary P3 full-session selected per checklist, disclosure of no separate timestamped pre-file, all three times); full 12 RTL exact +39.68% geo; gate 12/12 exact; q00 instrumented full-session +40.31% (1.4031x; uninstrumented SimX 1.4067x), first token +50.68%, per-token +30.90%; SimX +39.48% |
| D5 costs reported fully | PASS with measurement boundaries disclosed | section 4.6; area 0, full-chip measured power/energy on 30 candidate + 3 paired workloads, traffic/cycles, regressions, disclosures |

### 5.1 Main deviation numbers (B1.4 summary)

- Logical effort (earlier q1 ECO-view method check): 4.581 ns hand vs 4.596 ns
  STA (-0.015 ns, -0.3%); largest stage errors: stage 0 +0.913 ns (hand
  overestimate due fixed buf_2 drive/slew), stage 11 -0.342 ns and stage 15
  -0.268 ns (intrinsic/select/slew effects omitted by static logical effort).
  Current official q2 setup/hold equations are in §3.4.
- Elmore macro_rdata[27] (earlier q1 ECO-view method check): 25.846 ps hand vs
  26.761 ps OpenSTA extracted net delay (-0.915 ps, -3.42%).
- Clock power (official latency-2 views): **104.741397 mW** hand wire-only
  switching (323.275917553 pF clock wire cap) vs **226.275569 mW** OpenROAD
  Clock switching (hand is 53.71% lower; ratio 2.1603x; effective load
  698.381387 pF, missing 375.105469 pF pin/internal equivalent); OpenROAD also
  reports **288.161398 mW** Clock internal, making Clock total **514.437176 mW**
  (51.19% of the 1004.922649 mW base p1-seed01 full-chip sample; 30-candidate
  full-chip avg is **1005.437686 mW**).
- Simulator/package cycles: local official latency-2 baseline P3-MINI-01
  194,453 vs packaged `data/records/gpu.jsonl` 211,720 (-8.2%); packaged cycles
  come from the earlier regenerated timing/OpenRAM build, so all optimization
  ratios use matched local official latency-2 baseline/candidate RTL boards,
  while the official latency-2 full 1000×2 + Nano 12/12 gate replay independently
  verifies bit-exact function on the final views.
- Gate replay/power: official latency-2 full 1000×2 gate replay is **2000/2000
  exact** (284,412,526 cycles, 284,396,526 checked, 0 mismatches, 0 races) and
  gate-level Nano is **12/12 exact** (95,290,216 cycles, 95,290,120 checked,
  0 mismatches, 0 races); 30-candidate full-chip power average **1005.437686 mW**
  / total energy **30.648382 mJ**, paired3 power +0.029% / total energy
  -24.498% / equal-weight mean -17.184%; all top/block unannotated pins are
  physical `ANTENNA_*` diodes (non-antenna 0).
