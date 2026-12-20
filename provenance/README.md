# B2.1 / D.4 预注册时间线独立复核包（provenance）

本目录用于第 5 节第 4 项“B2.1/D.4 过程证据加固”：包内快照没有 `.git`，原
`verify_preregistration_chronology.py` 在没有 git 历史时只能跳过时间比较。这里
随包提供一个**过滤后的 git bundle**，让接收方不依赖原始仓库也能复核已公开的
三条补充预注册“先预测、后结果”的先后关系。

## 重要边界（如实说明）

- 原主改动（2026-12-16/17 `candidate_nano_sw`）的事前预测与原主改动的主指标
  预选文件**仍然缺失，未倒填、未补造**；本 bundle 不改变这一点。
- 原始仓库位于 `/mnt/d/student-mini-v1-cpu-gpu`（无 `.git` 的包快照之外）。
  bundle 是从该仓库导出的**过滤历史**：只含下表 6 个提交对应的预注册/结果文件，
  重新提交时保留原始 author/committer 名称、邮箱与日期，并在提交信息中写明原始
  提交 SHA（`[filtered B2.1/D.4 prereg history; original commit <sha>] ...`）。
  因此 bundle 内提交哈希与原仓库哈希不同，不是原仓库的完整镜像，也不是数字签名；
  “原始提交时间”来自原仓库提交元数据，详见 `b2_d4_original_git_log.txt`。
- `b2_d4_original_git_log.txt` 是在原始仓库直接运行
  `git log --diff-filter=A --format='%H %aI %s' -- <path>` 的原始输出。
- `b2_d4_filtered_git_log.txt` 是 bundle 内过滤提交的日志（含映射后的提交哈希）。

## 复核方法

```bash
python provenance/verify_b2_d4_bundle.py
```

需要本机有 `git` 和 Python 3（只用标准库）。脚本会把 bundle 克隆到临时目录，
检查三条“预注册首提交时间早于结果首提交时间”，并核对 bundled 历史文件字节与
当前包内文件 SHA-256 一致。当前结果：**PASS**。

## 三条时间线

| 实验 | 预注册文件 | 预注册首提交（原仓库） | 结果文件 | 结果首提交（原仓库） |
|---|---|---|---|---|
| CPU v2 BIOS 消融/功耗 | `b2_v2_preregistration.md` | `3afbbf41` 2026-12-17 09:09:38 +08:00 | `d3_ablation_results_v2.json` | `bb089dd8` 2026-12-17 11:07:07 +08:00 |
| CPU C.2 fused-u2 | `c2_experiments/c2_preregistration.md` | `8a398d87` 2026-12-18 12:28:49 +08:00 | `c2_experiments/c2_experiment_results.json` | `4f4befac` 2026-12-18 12:32:39 +08:00 |
| GPU scale+route-zero | `prereg_scale_route_20261220.md` | `e697dcdf` 2026-12-20 03:14:00 +08:00 | `verification_scale_route_20261220.json` | `47c0717e` 2026-12-20 03:40:48 +08:00 |

对今后任何新的 CPU/GPU 主改动，仍按既有规则：先在
`report/measurements/`（CPU）或 `evidence/b2_preregistration/`（GPU）提交含算式、
预计数与主指标选定的预注册文件，再构建/运行并把提交 SHA 与时间写入时间线。
