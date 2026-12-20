# student-mini-v1 设计与分析报告（2026-12-20 修订版 R2）

本目录随附根据 `student-mini-v1-final-package`（R2 修订版，2026-12-20）同步更新的报告：

- `student-mini-v1_设计与分析报告_文章版_优化版_60页_修订版.docx`
- `student-mini-v1_设计与分析报告_文章版_优化版_60页_修订版.pdf`
- `SHA256SUMS`：上述 DOCX / PDF 的 SHA-256

同步的修订点：
1. `checklist-evidence.json` A4.3 的 `evidence_index` 计数由 `679 files` 修正为 `752 report_workspace_files + 130 core_files + 9 sha256-bound referenced_hints = 891 sha256 bindings`；
2. `REPORT.md` / `README.md` 增加 B2.1 与 D.4 口径核对：B2.1 的 2 分依据为实测前提交、含算式与预计数值的补充预注册（CPU `3afbbf41 < bb089dd8`、`8a398d87 < 4f4befac`，GPU `e697dcdf < 运行`；`provenance/verify_b2_d4_bundle.py` 复核 PASS）；原主改动缺少历史 timestamped 事前预测/主指标预选文件只作披露、不倒填；D.4 主指标按清单规则取 P3 full session E2E 并同时列出三个时间；
3. 增加 GPU 基线对象核对：D.1 主口径采用匹配重跑 RTL 基线（1000 条总 164,373,973 cycles，ordinal 0 = 95,699），交付 `data/records/gpu.jsonl` 为更早构建对象（1000 条总 179,371,840 cycles，ordinal 0 = 104,582），同一候选板配对为 `1.367306×（+36.73%）`，主口径仍为 `1.257410×（+25.74%）`。

对应 R2 工作包分支：`final-deliverable-20261220-r2`（commit `c6ed3931de1cfd5c75abf14df876691cbe9f2236`）。
R2 压缩包（不纳入普通 git，因 GitHub 单文件 100 MB 限制）：
`E:\student-mini-v1-final-package-deliverable-20261220-r2.zip`，1,382,176,240 bytes，
SHA-256 `e13c23b49a502038a395d7ba2dd1c699e51507738e4f40caf38051c1ac5f0bfb`。
