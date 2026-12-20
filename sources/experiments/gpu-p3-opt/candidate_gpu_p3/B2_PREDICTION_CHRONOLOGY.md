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

Per the grading checklist B2.1 rule: when there is no date/version record, use what the
report states (其中“没有日期/版本记录，以文中写明的为准”). This file records the available
file timestamps and calculations; it does not fabricate an earlier preregistration.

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

## 2026-12-20 supplementary prospective preregistration (new combination, NOT a retroactive fix)

The original 2026-12-15 main-change disclosure above is unchanged: there is still no
standalone timestamped pre-file for the original fast-RNE + route-zero change.  To
strengthen the B2.1/B2.2 evidence chain prospectively, a new supplementary experiment
was **written and committed before building/running** a new combination
`COURSE_PROMOTION_GPU_FAST_SCALE=1 + COURSE_PROMOTION_P3_ROUTE_ZERO=1`
(`GPU-P3-A1-scale-route-prereg`, source `source/student_mini.cu` SHA-256
`d27059868a37f55f276fab1f30d0ff1b84bac04098e45ebc26105233e1fc1a9a`):

- Preregistration files: `evidence/b2_preregistration/prereg_scale_route_20261220.md`
  (SHA-256 `294918492b32aea728371156bfb7503369f596a59c80f34837f50430a6d649f3`) and
  `prereg_scale_route_20261220.json` (SHA-256
  `f325d2955a0a3847bf7769fd13e90a5ddfc1d0621f0aacc3ad82611143a6f6d9`).
- First commit introducing the preregistration (before build/run):
  `e697dcdf2f07ab01ca1add96f596c509c423714e` (2026-12-20T03:14:00+08:00,
  "GPU B2.1: pre-register supplemental scale+route-zero prediction before build/run").
- Formula/model: new combination = `scale_only` mechanism (fast power-of-two scale RNE)
  plus `route_zero` early exit, **without** fast q22; predictions were point cycles
  `93,827 / 101,043 / 136,609 / 245,214 / 28,200` for ordinals
  `0 (P1-MINI-01 s1) / 330 (P2-MINI-01 s1) / 660 (P3-MINI-01 s1) /
  670 (P3-MINI-02 s1) / 710 (P3-MINI-06 s1, route-zero)` with published tolerance
  ranges ±300/±350/±1,000/±1,500/±400 cycles, plus 5/5 bit-exact golden prediction
  and predicted sample geomean 1.920185x.
- Measured on the pinned GPU RTL board (same binary/harness/input, one case per
  process, counter class 0): cycles `94,151 / 101,360 / 137,872 / 247,574 / 28,065`;
  **5/5 exact vs golden**, all directional predictions hold, sample geomean
  **1.912305x** vs predicted 1.920185x (-0.41%).  Strict per-record ranges were
  **falsified on 3/5** records: ordinal 0 +324 cycles (+0.35%), 660 +1,263 (+0.92%),
  670 +2,360 (+0.96%); 330 (+317, +0.31%) and 710 (-135, -0.48%) stayed inside range.
  Explanation: the combined define changes code layout/instruction fetch (e.g. 660
  instructions 13,079 vs scale_only 12,984; 0: 8,748 vs 8,738), which the additive
  cycle model without layout did not include.  Predictions were not edited after
  seeing the data.
- Verification/raw evidence: `evidence/b2_preregistration/verification_scale_route_20261220.json`
  and `evidence/b2_preregistration/raw/` (5 enriched board records with
  case_id/operator/seed/input_sha256, gzipped RTL logs, board/build summaries).
  Runner: `scripts/run_b2_prereg_scale_route.py` (`build` then `verify`).

## 2026-12-20 prospective primary-metric record (no backdating)

`evidence/b2_preregistration/primary_metric_prospective_20261220.md` was
written and committed on 2026-12-20 as an advance selection of P3 full-session
time for **future** GPU Nano rebuild/revalidation runs. It explicitly does NOT
backdate the 2026-12-15 main build; the original missing standalone
pre-selection record remains disclosed in `D4_PRIMARY_METRIC.md`. Checked by
`sources/experiments/p3-opt/candidate_nano_sw/report/scripts/verify_preregistration_chronology.py`.

## 2026-12-20 machine-checkable hardening audit (no backdating)

- Audit file: `evidence/b2_preregistration/b2_d4_hardening_audit.json` (generated by
  `sources/experiments/p3-opt/candidate_nano_sw/report/scripts/build_b2_d4_hardening_audit.py`,
  `status=PASS`); verifier log:
  `sources/experiments/p3-opt/candidate_nano_sw/report/logs/preregistration_chronology_verify.log`
  (`summary: PASS`).
- Git chronology recorded in the audit (first-add commit / author time +08:00):
  - GPU supplemental scale+route-zero prereg `e697dcdf` 2026-12-20 03:14:00 <
    verification result `47c0717e` 2026-12-20 03:40:48;
    prereg SHA-256 unchanged `294918492b32aea728371156bfb7503369f596a59c80f34837f50430a6d649f3`.
  - CPU v2 prereg `3afbbf41` 2026-12-17 09:09:38 < result `bb089dd8` 2026-12-17 11:07:07;
    CPU C.2 prereg `8a398d87` 2026-12-18 12:28:49 < result `4f4befac` 2026-12-18 12:32:39.
  - Prospective GPU primary-metric record first added 2026-12-20 (does not backdate 2026-12-15).
- The audit explicitly records
  `historical_original_main_change.prediction_preserved_before_build = false` and
  `primary_metric_preselection_preserved_before_build = false`: no standalone timestamped
  pre-build prediction or primary-metric file existed for the original main change; this
  addendum only consolidates existing evidence and the report-stated analytical prediction
  (194,453 − 9,898×9.8 = 97,452.6 predicted vs 98,238 measured, +0.8%), and does not
  fabricate or backdate a historical record.
- Future rule (2026-12-20 onward): any GPU Nano rebuild/new candidate must commit its
  primary-metric selection (P3 full-session time) and pre-change prediction (formula +
  predicted numbers) before build/run; `verify_preregistration_chronology.py` checks first
  git-add times.
