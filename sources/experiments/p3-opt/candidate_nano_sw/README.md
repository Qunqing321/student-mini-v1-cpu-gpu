# CPU P3 + Nano software candidate（v2final 完整物理闭环）

本候选保持交付的 `VexRiscv_Full_4k` core、ISA、cache 与外设不变，只改 firmware/ROM；
v2 UART-IRQ workaround BIOS 解决了 canonical routed top 的 UART TX-pending 电平 IRQ 死循环。
2026-12-18 完成 **v2final 完整物理闭环**：25 个 registered ROM bank 用 v2 BIOS 行为源重新综合/布局布线/GDS/abstract，
top 用新 bank abstracts 重新布局布线/antenna repair/finish/GDS merge/签核；所有 routed-gate 与 D.5 功耗证据都在该 v2final 物理对象上重跑。

| item | value |
|---|---:|
| hardened ROM capacity | 12,800 words |
| baseline BIOS | 12,558 words |
| candidate BIOS (v2 UART-IRQ workaround) | **12,428 words** |
| spare | 372 words |

## 核心结果

| check | result |
|---|---|
| RTL records（v2 BIOS） | **1000/1000**，12 sessions，**12,000 checks, 0 mismatches** |
| RTL Nano | **12/12** token-exact |
| RTL boundary replay（v2） | 1000/1000，0 mismatch，11/11 weather tokens；非 gate netlist |
| **v2final routed gate weather** | **PASS**：1000/1000 records，0 payload mismatch，11/11 tokens（latency-aware） |
| **v2final routed gate q00..q11** | **12/12 PASS**：12,000 records，0 payload mismatch，全部题目 tokens exact |
| A2 四格 | **PASS**：baseline RTL / candidate RTL / baseline routed / candidate routed 各 1000/1000、0 mismatch |
| **v2final top physical** | **PASS**：setup +0.759638 ns，hold +0.254039 ns，Fmax 108.22 MHz，DRC 0，antenna 0，PSM clean |
| **v2final banks** | 25/25 DRC 0、antenna 0，min setup +1.861 ns，min hold +3.129 ns；12,800 words sweep 0 mismatch |
| release | **PROMOTE**，`candidate_gate_1000=true`，`candidate_power=true`，`promote=true` |
| P1 operator | 24,506.2 -> 22,074.7 cycles (1.1101x) |
| P2 operator | 40,836.5 -> 36,707.9 cycles (1.1125x) |
| P3 operator | 77,619.5 -> 45,167.4 cycles (1.7185x) |
| per-case geometric (checklist D.1) | **1.2769x (+27.69%)**（逐题比值几何平均）；three-operator mean-ratio geometric 1.2851x (+28.51%) 为辅助口径 |
| weather Nano E2E (RTL) | 12,581,881 -> **9,530,424 cycles (-24.25%)**；125.819 -> 95.304 ms @100 MHz |
| Nano P1 first token | 4,088,885 -> 3,118,971 cycles (-23.72%) |
| Nano P2 decode mean | 798,872 -> 641,120 cycles/token (-19.75%) |
| Nano P3 full session | 12,077,850 -> 9,530,424 cycles (-21.09%, same-session RTL basis) |

## v2final 物理对象

- top netlist SHA-256：`bf20c2f478c4d75166674f5c43c8462cb06cd4bc954da990552443adeed1ac15`；SPEF：`1c9aeabf9ca72f3d5b549559efe547aa81b806005f50f981ef485abd2a531bef`；SDC：`27c0ce337f21a5c6fa8ff1f2cb803fb8c3a810fbeb55cadd757d4e1425addd6f`；DEF：`0eada6ab3edcb55868e6a5900046b6ac9148f8a30b3cde4745db76269703fb3d`；ODB：`b6c5af697e224e840df38ee859d8166dad016fc064ccb2111500c63de4a5ad50`；
- top GDS：**b1597800ffb1f673c32d2a146df4e53326165c07b7bc1fab73fc3a38f333e63e**，400,808,406 bytes；GDS bank-frame audit：25/25 v2final bank cells populated & placed，all LEF cells matched GDS/OAS，no orphan cells；
- top：stdcells **270,258**，instance area **8,939,200 um^2**，die 5200×4600 um；25 v2final bank instances + 12 SRAM macros；
- 25 v2final banks：300×300 um、met4、density 0.25；全部重做 LEF/LIB/ODB/SDC/SPEF/GDS；`physical/bank_functional_sweep.json` 全 12,800 words 0 mismatch；
- v2final top GDS 是在旧 canonical top/bank ODB 被覆盖后，按 v2 BIOS 行为源完整重建的新签核对象；旧 v1canonical top/bank 证据仅在 git 历史中作为历史，不再驱动 release。

## D.5 功耗/能量/面积/流量

30-seed activity power 在 **v2final top ODB + 25 个 v2final bank ODB** 上重算（`power_activity_results.json`，`physical_variant=v2final`，30-record PASS；无 legacy bank ODB 复用）：

| operator | candidate mW | baseline mW | delta | candidate energy | baseline energy | delta |
|---|---:|---:|---:|---:|---:|---:|
| P1 | 184.662 | 180.297 | 2.42% | 23.23 uJ | 30.81 uJ | -24.59% |
| P2 | 186.218 | 180.788 | 3.00% | 23.46 uJ | 31.06 uJ | -24.49% |
| P3 | 177.363 | 184.026 | -3.62% | 58.80 uJ | 98.75 uJ | -40.46% |

SAIF annotation min **98.6267%**；OpenRAM analytical internal power 排除；Nano 能量估计 23.15 mJ -> 16.90 mJ（27.00%）。
面积：top 8,939,200 vs baseline 8,915,120 um^2（0.27%），bank total 370,861.73 vs 381,043.16 um^2（-2.67%）。
流量（v2 RTL，1000 records）：cycles 47,585,882 -> 34,670,586（-27.14%），ibus -47.17%，dbus -7.51%，DMA 480 -> 480；Nano traffic 9,530,424 cycles / 6,218,094 instr / 1,536,896 ibus / 1,371,584 dbus。

> D.5 v2final 功耗披露：瞬时平均总功耗 P1/P2 比旧 baseline 高 +2.42%/+3.00%（均 <5% 晋升上限），P3 为 −3.62%；能量仍全部下降（−24.5%/−24.5%/−40.5%）。原因：v2final 完整重建了 top/bank 物理对象，且 v2 BIOS 下实际执行完整 workload（旧 v1canonical 证据为历史对照）。

## 证据

`results.json`、`release-entry.json`、`promotion.json`、`version_binding.json`、`power_activity_results.json`、`physical/top_physical_results.json`、`physical/bank_physical_results.json`、`physical/gds_manifest.json`、`physical/gds_bankframes_audit.json`、`physical/bank_functional_sweep.json`、`fullsoc/nanosw10_uarthack_verilator_summary.json`、`fullsoc/nanosw10_uarthack_nano12_routed_summary.json`、`report/measurements/a2_four_place_summary.json`、`report/measurements/d5_canonical_nanosw_top.json`、`firmware_workaround/v2final_physical_closure.json`。

## 披露

- v2 BIOS UART-IRQ workaround 只改 `libbase/uart.o` 并重链接 BIOS（object diff 证明）；所有 v1 历史证据保留在 git 历史中，不作为当前证据。
- 规范 10 ns routed-gate 的 raw cycles/instructions/bus counters 因 latency cuts 与 RTL 不同；性能收益只用 RTL 计数，routed gate 只按 latency-aware 比较 payload/tokens。
- **A3.2**：冻结模型的 √5 开放问题回答“我无法获知实时天气”，答非所问，按实际扣分披露。
- **A4.1**：一键 CPU 复现已提供（`report/one_click_reproduce_cpu.sh`、根 `Dockerfile`、`report/ONE_CLICK_REPRO.md`、实测日志 `report/logs/one_click_repro.log`，已实跑 `--with-sqrt5` 得到 `ALL CHECKS PASSED`）；完整 25 bank/top 物理与功耗从源码重建仍需外部 LiteX/VexRiscv/ORFS/OpenRAM 环境与镜像。
- **B2.1**：原主改动的历史事前预测记录缺失，不编造；已用两个真正先预测后实测的预注册实验补充（`baseline_flags_on` 与 v2 消融/功耗实验）。**下一版改动前强制预注册**：复制 `report/measurements/preregistration_template.md` / `.json`，在 build/run 前填写并提交含算式、P3 完整会话主指标与三个时间数值预测的 `prereg_<change_id>_<date>.{md,json}`；当前 docs/evidence-only 前瞻记录示例为 `next_revision_prereg_20261220.md/.json` 与 `primary_metric_prospective_20261220.md`（均不倒填原主改动历史）。
- D.3 v2 消融与 D.5 v2final 功耗/能量均已重跑；旧 v1 消融/旧 v1canonical 功耗/旧 top 证据只保留为历史。
