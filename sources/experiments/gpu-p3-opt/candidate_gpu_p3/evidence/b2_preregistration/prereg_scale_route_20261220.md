# B2.1 / B2.2 补充预注册实验（GPU，2026-12-20）

## 目的与如实披露

- 原主改动（2026-12-15 的 `GPU-P3-A1-fast-rne-route-zero`）没有保存带时间戳的事前预测文件；
  本文件**不是**对 2026-12-15 的事后补造，原披露见 `B2_PREDICTION_CHRONOLOGY.md`。
- 本文件是 2026-12-20 新建的一个**真正的先预测、再构建、再实测**的补充实验，用来补强
  GPU 部分的 B2.1/B2.2 预注册证据链。预测写于构建/运行新变体之前，提交到仓库后才执行。
- 实验变体：`GPU-P3-A1-scale-route-prereg`，设备源码与主候选相同（`source/student_mini.cu`，
  SHA-256 `d27059868a37f55f276fab1f30d0ff1b84bac04098e45ebc26105233e1fc1a9a`），只启用两个
  define：`COURSE_PROMOTION_GPU_FAST_SCALE=1` + `COURSE_PROMOTION_P3_ROUTE_ZERO=1`。
  这是对已有两个单因素消融（`scale_only`、`route_only`）之外**尚未实测的新组合**：
  fast scale-to-Q5.11 的 power-of-two 直接 RNE + P3 `route==0` 早退，但**不含** fast q22
  requantize（即不是最终候选的 `FAST_RNE`）。
- 环境：与官方 latency-2 本地 RTL board 相同（pinned RTL simulator/runtime、冻结
  `work/optimization/inputs.bin`、one-case-per-process、counter class 0、`VORTEX_PROFILING=0`）。

## 预测依据（只使用预测时刻以前已有的数据）

已有同一 harness 的实测（`work/optimization/board_baseline`、`board_candidate_p3fast`、
`ablation_full_summary/ablation.jsonl`）：

| ordinal | case | seed | baseline cycles | scale_only cycles | route_only cycles | 最终候选 cycles |
|---:|---|---:|---:|---:|---:|---:|
| 0 | P1-MINI-01 | 1 | 95,699 | 93,827 | 95,732 | 93,975 |
| 330 | P2-MINI-01 | 1 | 102,922 | 101,043 | 102,962 | 101,220 |
| 660 | P3-MINI-01 | 1 | 194,453 | 136,609 | 195,146 | 99,007 |
| 670 | P3-MINI-02 | 1 | 360,474 | 245,214 | 361,862 | 169,978 |
| 710 | P3-MINI-06 | 1 | 338,625 | 223,807 | 28,237 | 28,084 |

模型（基于源码分支与上述单因素测量）：

- P1/P2（ordinal 0/330）：不执行 P3 代码，`P3_ROUTE_ZERO` 不应产生有效收益；
  `FAST_SCALE` 在 `shift<0` 的 power-of-two scale 分支省去运行时移位计数循环。
  预测新组合 ≈ `scale_only` 实测值，容差 ±300/±350 cycles（覆盖代码布局/编译噪声）。
- P3 非 route-zero（660/670）：`P3_ROUTE_ZERO` 不早退；新组合只保留 fast scale，
  q22 requantize 仍走通用除法路径，因此应接近 `scale_only`（明显慢于含 fast q22 的
  最终候选 99,007/169,978），预测 136,609 ± 1,000 / 245,214 ± 1,500 cycles。
- P3 route-zero（710）：`route==0` 在 gate/up 计算前早退，`FAST_SCALE` 的收益被旁路，
  预测接近 `route_only` 28,237 与最终候选 28,084，取 28,200 ± 400 cycles。
- 正确性预测：5/5 条记录 `complete=true`、exit code 0、status=OK，输出 bits/selected/
  primitive 与冻结 golden（`data/records/gpu.jsonl`）逐位一致。
- 方向预测：5 条样本的几何平均加速（baseline/新组合）预计约 **1.92x**（样本为定向挑出的
  P1/P2/P3 代表记录，仅用于验证模型，不作为 D.1 全体 1000 题估计）。

## 点预测与可证伪区间

| ordinal | case | baseline | 预测 cycles | 容差 | 预测范围 | 关键方向判断 |
|---:|---|---:|---:|---:|---|---|
| 0 | P1-MINI-01 | 95,699 | 93,827 | ±300 | 93,527–94,127 | 与 scale_only 一致；明显快于 baseline |
| 330 | P2-MINI-01 | 102,922 | 101,043 | ±350 | 100,693–101,393 | 与 scale_only 一致 |
| 660 | P3-MINI-01 | 194,453 | 136,609 | ±1,000 | 135,609–137,609 | 慢于最终候选 99,007；快于 baseline |
| 670 | P3-MINI-02 | 360,474 | 245,214 | ±1,500 | 243,714–246,714 | 慢于最终候选 169,978；快于 baseline |
| 710 | P3-MINI-06 | 338,625 | 28,200 | ±400 | 27,800–28,600 | 与 route_only/final 接近 |

若任一条实测落在范围外或输出不 exact，将按 B2.2 如实记录误差与原因，不修改本预测文件。

## 验证方式

1. 通过仓库提交锁定本文件与 `prereg_scale_route_20261220.json`（记录提交 SHA 与时间）。
2. 在 `/mnt/d/student-mini-v1-gpu-resign` 用 `scripts/make_gpu_variant.py
   b2_prereg_scale_route` + `scripts/build_gpu_variant.sh` 构建新变体；
3. 用 `scripts/run_gpu_board.py ... --ordinals 0,330,660,670,710 --workers 5` 运行 RTL board；
4. 用 `scripts/run_b2_prereg_scale_route.py verify` 逐条对照预测、golden 与实测并生成
   `verification_scale_route_20261220.json`（原始 records/logs 复制进本目录）。
