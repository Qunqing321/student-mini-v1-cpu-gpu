# Phase 2 全量 trace replay 状态

> **历史归档说明（2026-12-18）**：本文件为 v2final 闭环前的历史过程/中间状态记录，其中的 HOLD / FAIL / in-progress / 待完成 仅为当时状态，不再代表当前交付。当前最终状态为 **PROMOTE**：v2final top/25 bank 物理签核 PASS，routed-gate weather 1000/1000 + q00..q11 12/12 sessions PASS，D.3 v2 五变体 PASS，D.5 v2final 30-window power PASS。最终口径见 `candidate_nano_sw_report.md`、`evidence_map.md`、`../release-entry.json`。


更新时间：2026-12-16 23:55:34

| Replay | 进度 cycles | 记录数 | mismatch.log | CPU complete | Nano complete | Nano tokens |
|---|---:|---:|---:|---|---|---|
| preroute_full | 134000000 / 134101817 (99.9%) | 1000 | 0 bytes | True | True | [67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4] |
| routed10_full | 119000000 / 134101817 (88.7%) | 1000 | 0 bytes | True | False | [] |
| routed10_eco_full | 101000000 / 134101817 (75.3%) | 890 | 0 bytes | False | False | [] |
