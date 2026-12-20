# CPU 部分自评对照表（candidate_nano_sw v2final）

> 口径：清单 `清单-个人-设计与分析.md` 中 **CPU 可归属检查点**（不含 GPU 专属的 A3 5 分与 D 的 GPU 10 分；CPU 口径满分 **85**）。
> 当前自评：**84 / 85**（A 34/35、B 20/20、C 20/20、D-CPU 10/10）。A/B/C 中有少量主观项，严格评阅可能有 ±1~3 分浮动。
> 所有证据路径相对于 `sources/experiments/p3-opt/candidate_nano_sw/`；候选交付状态以 `candidate_nano_sw/release-entry.json` 的 **`PROMOTE`** 为准；仓库根目录 `release.json` 仍是 baseline 包的 `PARTIAL_NOT_RELEASED`，不等于候选状态，也不影响本表。

| 编号 | 检查点 | 满分 | 自评 | 证据（文件 + 位置 + 数字） | 为什么是这个分 |
|---|---|---:|---:|---|---|
| A1.1 | 数据类型 | 2 | **2** | `SPEC.json numeric`；`report/measurements/a2_four_place_summary.json`（四格各 1000/1000，payload 0 mismatch） | INT8 输入 / INT32 点积 / Q5.11 / Q1.15 / BF16 输出与 SPEC 一致；候选只改固件/ROM，未声明硬件合同偏差 |
| A1.2 | 数值范围 | 2 | **2** | `report/measurements/a1_cpu_case_coverage.json`（1000 PASS；覆盖 scale-inf/nan/0、饱和、bad-split、bad-expert、dma-error 等） | 饱和、上下界、K≤4、split∈{1,2,4} 均遵守且边界已测 |
| A1.3 | 舍入与饱和 | 2 | **2** | `a1_cpu_case_coverage.json`（rne-{positive,negative}-{even,odd} 各 30 条、saturate-min/max 各 30 条）；四格记录对 golden 0 mismatch | BF16 就近舍入/半值取偶/饱和逐位一致 |
| A1.4 | 版本绑定 | 2 | **2** | `version_binding.json`、`VERSION_BINDING.md`（core/BIOS/SIM_ROM/SPEC/golden/Nano/model_card/toolchain 的 SHA 与版本） | 硬件、模型、测试集、工具链版本全部写明（已知 stale d5 哈希已修正） |
| A2.1 | 基本功能 | 4 | **4** | `report/measurements/a2_four_place_summary.json`；`cpu_records_{candidate,baseline_routed,candidate_routed}.jsonl`；`data/records/cpu.jsonl` | CPU 四格 1000/1000，01–12 类通过率 100% → 4×100%=4 |
| A2.2 | 数值边界 | 4 | **4** | 同上；13–24 类（all-zero/int8-min/max/rne*/saturate* 等）通过率 100% | 4×100%=4 |
| A2.3 | 布局与非法输入 | 4 | **4** | 同上；25–30 类（scale-zero/negative/nan/inf、dma-error 等）通过率 100% | 4×100%=4 |
| A2.4 | 协议与恢复 | 4 | **4** | `report/measurements/a24_cpu_protocol_qualification.json`；`report/logs/cpu_protocol_a24/`（baseline RTL / candidate RTL / baseline routed / candidate routed 各 90/90；MINI-31 反压 30 + MINI-32 hold 30 + MINI-33 reset-recovery 30；routed 全部 90+90 条门级逐周期 exact replay，0 mismatch、0 races） | 4×100%=4；`completions=1`、`stability_violations=0`、reset 30/30 clean、payload 逐位一致；四处都测完，系数 ×1，A2 合计 16/16 |
| A3.1 | 12 道冻结题（CPU） | 1 | **1** | `nano12/result.json`（12/12 token_exact）；`nano12/q00..q11-console.log` | 12/12 tokens 逐 token 一致 |
| A3.2 | 开放问题（CPU） | 1 | **0** | `report/measurements/a3_sqrt5_open_question_rtl.json`；`report/logs/open_q_sqrt5_v2_rtl_console.log`（prompt_tokens=8，status=0 count=11，tokens `67,69,84,97,90,56,71,51,82,8,4`） | 回答仍是天气模板“我无法获知实时天气”，答非所问；原始 RTL 日志已补，但答案错误，维持 0/1 |
| A3.3 | 不编造（CPU） | 1 | **1** | 同上 v2 RTL 原始日志 + `report/measurements/a3_nano_interpretation.md`；`sources/experiments/p3-opt/nano_sqrt_results.json` host reference | 回答原文为天气模板拒答，不构成编造具体事实；答非所问不算编造 |
| A3.4 | 讲清原因（CPU） | 1 | **1** | `report/measurements/a3_nano_interpretation.md`（11,344 参数、hidden=16、vocab=256、context=32） | 用语料/词表/参数量解释为什么这样回答 |
| A3.5 | 真实执行（CPU） | 1 | **1** | `nano12/result.json`（RTL 12/12）+ `fullsoc/nanosw10_uarthack_nano12_routed_summary.json`（v2final routed 12/12 sessions、12000 records、0 mismatch、tokens exact） | 回答来自 RTL 仿真并在布线后网表复现 token 相同 |
| A4.1 | 环境与命令 | 2 | **2** | `report/one_click_reproduce_cpu.sh`；`report/ONE_CLICK_REPRO.md`；根 `Dockerfile`；`report/repro_assets/ASSETS.json`；`report/logs/one_click_repro.log`；`verify_all.py`/`verify_candidate_numbers.py`（44/44 PASS）；根 `verify_release.py` problem_count=0 | 一键脚本/Docker 从安装最小工具（python3/gcc/libc6-dev/libstdc++6）到得到结果一次跑完：证据校验 + 重编运行 C.1 host 实验 + 重放 v2 RTL q06 1000 records/Nano（与打包 console 逐字节一致）；`--with-sqrt5` 复现 A3 √5；完整实跑 `--with-sqrt5` 日志已存 `report/logs/one_click_repro.log`（`ALL CHECKS PASSED`）；完整 ORFS/OpenRAM 物理重建入口另列 |
| A4.2 | 种子与输入 | 2 | **2** | `report/measurements/a4_input_seed_manifest.json`（seeds 1..10，1000 条 input SHA 对齐）；records 均带 seed/input_sha256 | 每次运行的种子和输入校验值均在 |
| A4.3 | 原始证据 | 2 | **2** | `report/evidence_index.json`（绑定 891 条 sha256：752 个 report_workspace_files + 130 个 core_files + 9 个 referenced_hints，含 A2.4 四处协议 completion 与全部 90+90 门级 replay 原始记录）；`report/logs/`（含 `open_q_sqrt5_v2_rtl_console.log`、`nanosw_v2final_6_finish.rpt`、`cpu_protocol_a24/`）；`power_activity_results.json`；`physical/*.json` | 主要结论均可追溯原始日志/数据文件；√5 原始日志与 A2.4 协议证据已补齐 |
| B1.1 | 关键路径手算 | 2 | **2** | `report/measurements/b1_handcalc.md` §B1.1；`b1_logic_effort_vs_sta_v2final.csv`（11 级）；`logs/nanosw_v2final_6_finish.rpt` | v2final 当前对象：逻辑努力逐级估算 3.84 ns vs STA 数据路径 4.73 ns（低估 18.8%），且含 STA 逐级对照 |
| B1.2 | 长连线手算 | 2 | **2** | `b1_handcalc.md` §B1.2；`b1_elmore_vs_spef_v2final.csv`；`b1_elmore_spef_raw_v2final.json` | v2final：Elmore 0.9213 ns vs STA 连线 0.88 ns（+4.7%）；逐网表列 C/R/段数 |
| B1.3 | 功耗手算 | 2 | **2** | `b1_handcalc.md` §B1.3；`b1_power_alpha_cv2f_data_v2final.csv`；`logs/nanosw_v2final_6_finish.rpt` report_power | v2final：α=0.02455 来源 P1 seed1 toggles/pins/cycles；αCV²f 8.891 mW vs switching 42.84 mW（20.75%）；SPEF 59202 nets/1117.7148 pF |
| B1.4 | 解释偏差 | 2 | **2** | `b1_handcalc.md` §B1.4（偏差表） | 写出差多少、差在哪并用数据支持：18.8%、+4.7%、20.75%、+1.6% 均有原因与数据 |
| B2.1 | 先预测 | 2 | **2** | `report/measurements/b2_prediction_new_experiment.md`（2026-12-16 23:50:57 预测，早于构建/回放）；`b2_v2_preregistration.md`（2026-12-17 09:05:46，提交 `3afbbf4`，SHA `b0a02d...`）；`c2_experiments/c2_preregistration.md`（提交 `8a398d87`）；`b2_v2_prediction_results.md`；`b2_chronology_and_provenance.md` | 原主改动历史预测缺失已披露不编造；两个真正“先预测后验证”的预注册实验及 C.2 单因素预注册含算式与预计值、提交早于实测；仅面向未来重验的提前主指标记录 `primary_metric_prospective_20261220.md` 不倒填历史 |
| B2.2 | 再验证 | 2 | **2** | `b2_prediction_new_experiment.md`（预测/实测并列表，误差 −20.4%~+38.5%）；`b2_v2_prediction_results.md`（误差 ≤0.175%，严格区间部分证伪并解释） | 实测对照预测并说明为什么差（源码×flags/布局交互、BIOS 时序偏移与布局交互） |
| B2.3 | 讲取舍 | 2 | **2** | `report/measurements/b2_tradeoffs.md`（baseline / candidate / candidate_cfu / candidate_nano_sw / nano-gain 对照表） | 比较 4 个以上方案；速度、面积、功耗、物理/签核状态各得到/付出均写明；CFU 物理/面积/功耗未做如实列代价；candidate_nano_sw v2final 已更新 |
| B3.1 | 时序方程 | 1 | **1** | `report/measurements/b3_timing_equations.md`；`logs/nanosw_v2final_6_finish.rpt` | v2final：setup `12.94−12.18=+0.76 ns`（+0.759638）；hold `3.14−2.89=+0.25 ns`（+0.254039），与报告一致 |
| B3.2 | 测试条件 | 1 | **1** | `report/report_sections_b3_c.md` 条件表；`power_activity_results.json`；`measurements/b1_handcalc.md` §B1.3；`physical/top_physical_results.json` | sky130hd tt / 25°C / 1.8V / 100 MHz（10 ns）齐全；活动/翻转率 α=0.02455 toggles/pin/cycle 与 SAIF annotation 98.6267% 已写入条件表；fullsoc 12 ns 单独标注（历史） |
| B3.3 | 正确性论证 | 1 | **1** | `report/report_sections_b3_c.md` §B3.3；`data/golden/vectors.jsonl`；`a2_four_place_summary.json` | 标准答案来源（golden vectors）和逐位比较方法写明；四格 0 mismatch |
| B4.1 | 一图一论点 | 1 | **1** | `report/report_sections_b3_c.md` §B4.1；最终报告 | 每张/每表单一论点，无无结论截图 |
| B4.2 | 口径不混 | 1 | **1** | `report/report_sections_b3_c.md` §B4.2；最终报告 §2/§6 | 硬件周期 vs 墙钟、10 ns vs 12 ns、RTL vs routed、routed raw cycles latency-changed 都分开写 |
| B4.3 | 来源与未完成 | 1 | **1** | `report/report_sections_b3_c.md` §B4.3；最终报告 §7；`report/README.md`；`report/measurements/HISTORICAL_INDEX.md` | 写明引用来源、工作包自带 vs 新改、仍未完成项（A3.2/B2.1 以及完整 EDA 物理重建边界） |
| C.1 | 原理 | 5 | **5** | `report_sections_b3_c.md` §C1；`report/measurements/c1_experiments/c1_experiment_summary.md`；`c1_experiment_results.json`；`c1_preregistration_round2.md`（提交 `28a53b0`，SHA `360f67bd...`） | 讲清三算子/定点格式/CPU-GPU 差异/配置边界；配置越界返回 BAD_*；BF16 截断改变 543/1000 条记录/3248 输出值；Q5.11/Q22 变体 0 变化；预注册 BF16 half-up：5 条 tie 单元测试全中、交付集 196 条/592 输出值变更证伪“均匀尾数期望 0.094”预测，并解释固定点精确 tie 分布与适用范围（先预测、再验证、说清范围） |
| C.2 | 瓶颈 | 5 | **5** | `report_sections_b3_c.md` §C2；`results.json`；`physical/top_physical_results.json`；`measurements/c2_experiments/c2_preregistration.md`（提交 `8a398d8`，SHA `e2d7bc46...`）；`c2_experiment_results.json`；`c2_experiment_summary.md`；`logs/c2_fused_u2_console.log` | 周期数/访存/关键路径指出 P3 瓶颈；预注册单因素改动 P3 fused-u2：预测 P3 指令 −9.5~−13.3%、cycles 41,600~43,000，实测指令 −11.29%、cycles 45,167→41,517（−8.08%，点误差 −1.85%）命中；P1/P2 布局 −3.13%/−4.53%、Nano +0.086% 偏差逐项解释（I-cache/布局、Nano 独立对象前提错误），并说明模型适用范围；1000/1000 payload、11/11 tokens 一致 |
| C.3 | 实验设计 | 5 | **5** | `report_sections_b3_c.md` §C3；`d3_ablation_results_v2.json`；`fullsoc/mapped5_fixed_replay_summary.json`；`fullsoc_physical_results.json`；`d5_canonical_nanosw_top.json` | 同输入/seed/时钟；五变体 v2 消融 + 2×2 根因消融 + 负结果对照；排除其他解释，写明测量边界（annotation、macro power 排除、instrumentation cycles、零延迟 gate） |
| C.4 | 反思与迁移 | 5 | **5** | `report_sections_b3_c.md` §C4；`b1_handcalc.md` §B1.4 | 手算失效点有 v2final 数据（18.8%、4.7%、20.75%）；给出高 RC 工艺、增大 I-cache、显式同步读流水三条可验证迁移预测 |
| D.1 | 算子变快（CPU） | 3 | **3** | `results.json operator_cycles`：P1 1.1101×、P2 1.1125×、P3 1.7185×；`cpu_records_candidate.jsonl` 逐题比值几何平均 **1.276881×（+27.69%）**（清单 D.1 口径），三算子均值比几何平均 1.2851×（+28.51%）为辅助口径；1000 条 0 变慢（最小 1.0238×） | 逐题几何平均 +27.69% ≥5%，满分 |
| D.2 | 有效晋升（CPU） | 2 | **2** | `release-entry.json`（PROMOTE，全部 gates true）；`a2_four_place_summary.json`（四格 1000/1000）；`fullsoc/nanosw10_uarthack_verilator_summary.json` + `nano12_routed_summary.json`（routed weather 1000/1000 + 12/12 sessions）；`physical/top_physical_results.json`（setup +0.759638/hold +0.254039/DRC 0/antenna 0）；`routed_gate_cycle_comparison.json`（同条件 100 MHz，routed raw 整体几何 1.1858×） | RTL 与 routed 四格全对、条件相同、提速 ≥0.1%、从原始版本改起、v2final 重新签核满足；routed raw counters 已披露 latency-changed 非正式性能口径 |
| D.3 | 说清原因（CPU） | 2 | **2** | `report/measurements/d3_ablation_results_v2.json`；`d3_ablation.md`；`report/logs/ablation_v2_*` | 五变体逐一关闭/组合对照，各 1000/1000 records、11/11 tokens；P3 收益、Nano 收益、flags 交互均有数据支持 |
| D.4 | 小模型变快（CPU） | 2 | **2** | `results.json nano`：P3 full session E2E 12,581,881 → 9,530,424 cycles（−24.25%）；P1 first token −23.72%；P2 decode −19.75%；`b2_chronology_and_provenance.md` §3（披露原主改动无独立事前主指标文件）；`primary_metric_prospective_20261220.md`（2026-12-20 起面向未来重验的提前选定，不倒填） | 主指标 ≥2%，三个时间均列出；原缺失已披露，新记录仅对未来生效 |
| D.5 | 代价报全（CPU） | 1 | **1** | `d5_canonical_nanosw_top.json`（面积 top +0.27%、bank −2.67%；P1/P2/P3 184.662/186.218/177.363 mW；能量 −24.59/−24.49/−40.46%；流量 cycles −27.14%、ibus −47.17%、dbus −7.51%）；`routed_gate_cycle_comparison.json`（routed raw 330/1000 更高、20 条 >5%（≥5% 共 21 条）、最大 +9.15%；RTL 0 条变慢） | 面积/功耗/能量/流量/回退均已报；有题变慢（routed raw 口径）已披露并说明为 latency-changed；无漏报 |

## A2 计算

- CPU 四类通过率均为 100%：A2.1 4/4、A2.2 4/4、A2.3 4/4、A2.4 4/4，相加 = 16。
- 四处都测完（优化前 RTL / 优化前 routed / 优化后 RTL / 优化后 routed）→ 系数 ×1。
- **A2 = 16 × 1 = 16 / 16**。

## 仍未拿到的分数

- **A3.2（−1）**：模型对 √5 仍输出天气模板，非“如实说不知道”。
- 若只看优化 D 分项：**CPU 10/10**；若完整 100 分清单还含 GPU 专属项，本表未评 GPU。
