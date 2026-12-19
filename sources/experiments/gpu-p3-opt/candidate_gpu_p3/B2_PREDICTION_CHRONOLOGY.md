# B2.1 Prediction chronology and evidence disclosure (GPU)

Date: 2026-12-19. Candidate: `GPU-P3-A1-fast-rne-route-zero`.

## What is claimed

`GPU_REPORT.md` ?4.2 states that the analytical prediction was derived from baseline-only
instruction counts and the observed ~9.8 cycles/instruction slope before building the
split variants, and explicitly discloses that **no standalone timestamped pre-file was
preserved**:

> Prediction was derived from baseline-only instruction counts and the observed
> ~9.8 cycles/instruction slope (the same analytical model was used before building
> the split variants; no standalone timestamped prediction file was preserved, so
> this chronology is disclosed).

Per the grading checklist B2.1 rule: "????????????????????????"
(if there is no date/version record, use what the report states). This file records the
available file timestamps and calculations; it does not fabricate an earlier preregistration.

## Predictions and measurements

- Baseline rebuilt P3-MINI-01 ordinal 660: `194,453 cycles / 18,856 instructions`
  (`work/optimization/board_baseline/records/0660-c0.json`).
- Removed unrolled shift-loop instructions: `9,898`; observed slope `9.8 cycles/instr`.
- Predicted fast-RNE cycles: `194,453 - 9,898 * 9.8 = 97,452.6` (reported ~97.5k).
- Measured earlier fast-RNE-only variant (`build/fast_rne`, log `run-660-c0.log`,
  `PERF: instrs=8958, cycles=98238, IPC=0.091`): **98,238 cycles** (+0.8% vs prediction;
  explanation: changed instruction mix/cache and fixed command startup term).
- Route-zero early exit prediction: near ~25k-cycle command startup floor; measured
  P3-MINI-06 `28,084 cycles / 1,990 instructions` (12.06x vs baseline 338,625/33,448),
  extra 3,084 cycles from descriptor/validation, 16-word output writes and primitive handling.
- Evidence JSON: `work/optimization/c2_bottleneck_closure.json` (`predictions.fast_rne`,
  `predictions.route_zero`); report sections ?4.1/?4.2/?4.8.

## Available filesystem timestamps (preserved from 2026-12-15 work)

These timestamps are from the source workspace `D:\student-mini-v1-gpu-resign`; they are
recorded for transparency and are not a substitute for a pre-written prediction file:

| file/dir | mtime |
|---|---|
| `work/optimization/build/runtime_inline` | 2026-12-15 00:48:00 |
| `work/optimization/build/fast_rne_noinline` | 2026-12-15 00:50:51 |
| `work/optimization/build/fast_rne/run-660-c0.log` (measured 98,238) | 2026-12-15 00:51:21 |
| `work/optimization/build/p3_fast` | 2026-12-15 00:56:33 |
| `work/optimization/build/final_candidate` | 2026-12-15 01:25:08 |
| `work/optimization/board_candidate_p3fast/records/0660-c0.json` (99,007) | 2026-12-15 01:29:08 |
| `work/optimization/build/scale_only` | 2026-12-15 01:50:46 |
| `work/optimization/build/q22_only` | 2026-12-15 02:02:36 |
| `work/optimization/build/route_only` | 2026-12-15 02:14:52 |

Note: `98,238` is the earlier fast-RNE-only variant; final combined candidate on the
published 1000-record board is `99,007 cycles / 9,040 instructions` for P3-MINI-01.
