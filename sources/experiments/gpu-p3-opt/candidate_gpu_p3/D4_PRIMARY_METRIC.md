# D4 Primary metric selection and three-time reporting (GPU)

Date: 2026-12-19. Candidate: `GPU-P3-A1-fast-rne-route-zero`.

## Rule and selected primary metric

Checklist D.4: “小模型的主指标在动手前选定：主要改 P1，看首个 token 的时间；改 P2，看每个 token 的时间；改 P3，看整次会话的时间。三个时间都要写出来。”

This candidate primarily changes P3 (`COURSE_PROMOTION_P3_ROUTE_ZERO=1` and P3-heavy
fast-RNE); the selected primary metric is **P3 full-session time** (`full_session_cycles`).
The same metric name is recorded in `release-entry.json` / `results.json` (`primary_metric:
P3 full session E2E`) and `GPU_REPORT.md` ?2.2/?4.5.

Disclosure: the metric choice follows the checklist rule for a P3 candidate, but no
separate standalone timestamped pre-selection file was preserved. This file consolidates
the selection and all three required times from existing measured evidence without
inventing an earlier timestamp.

## Three times (representative q00 RTL with observation-only mcycle reads)

Source: `work/optimization/nano_rtl_q00_summary.json`; baseline and candidate use the same
instrumented build and produce token/state hash
`9f09f7b7c623629536085b3cd47ce6d306ead860a2f0931cd1977b75a7ca05ac`.

| metric (RTL cycles) | baseline | candidate | speedup | gain |
|---|---:|---:|---:|---:|
| primary: full session PERF cycles | 6,671,159 | 4,754,659 | 1.4031x | +40.31% |
| first-token latency | 3,652,275 | 2,423,879 | 1.5068x | +50.68% |
| mean inter-token decode | 970,739.3 | 741,613.7 | 1.3090x | +30.90% |

Full 12-question uninstrumented RTL: 12/12 exact, total cycles 132,751,799 -> 95,244,669,
geometric-mean cycle speedup 1.396825x (+39.68%); SimX 12/12 exact +39.48%.
Gate-level Nano 12/12 exact (official latency-2 final views), 95,290,216 cycles checked,
0 mismatched cycles/races. Evidence: `work/optimization/nano_rtl_summary.json`,
`work/optimization/nano_rtl_q00_summary.json`,
`work/optimization/official_latency2_evidence/nano/nano_verified_summary.json`.

## 2026-12-20 prospective re-selection record (no backdating)

`evidence/b2_preregistration/primary_metric_prospective_20261220.md` is a new,
commit-timestamped prospective selection of the same P3 full-session primary
metric (with first-token, per-token and full-session reporting requirements)
for **any GPU Nano rebuild/revalidation from 2026-12-20 onward**. It explicitly
discloses that it does NOT backdate the original 2026-12-15 build and that
`D4_PRIMARY_METRIC.md` itself first entered git on 2026-12-19; the original
build's missing standalone pre-selection record remains disclosed unchanged.
The CPU/GPU pre-registration chronology and SHA-256 bindings are checked by
`sources/experiments/p3-opt/candidate_nano_sw/report/scripts/verify_preregistration_chronology.py`.

## 2026-12-20 machine-checkable D.4 audit (no backdating)

- Audit file: `evidence/b2_preregistration/b2_d4_hardening_audit.json` (generator:
  `sources/experiments/p3-opt/candidate_nano_sw/report/scripts/build_b2_d4_hardening_audit.py`,
  `status=PASS`); verifier log:
  `sources/experiments/p3-opt/candidate_nano_sw/report/logs/preregistration_chronology_verify.log`
  (`summary: PASS`).
- The audit explicitly records
  `historical_original_main_change.primary_metric_preselection_preserved_before_build = false`
  and `prediction_preserved_before_build = false`: the original 2026-12-15 GPU build has no
  standalone timestamped primary-metric preselection file; `D4_PRIMARY_METRIC.md` first
  entered git on 2026-12-19 and is a consolidation of existing measurements, not an old
  pre-build record.
- Re-stated measured D.4 three times (all from the same observation-only `mcycle`-instrumented
  q00 RTL pair, tokens/state hash identical): primary P3 full-session 6,671,159 → 4,754,659
  cycles (+40.31%); P1 first-token 3,652,275 → 2,423,879 (+50.68%); P2 mean inter-token
  decode 970,739.3 → 741,613.7 (+30.90%). Uninstrumented full 12-question RTL remains
  12/12 exact, total 132,751,799 → 95,244,669 cycles, geometric-mean +39.68%;
  `evidence/nano_rtl_q00_summary.json` SHA-256 is bound in the audit JSON.
- Future rule (2026-12-20 onward): commit the primary-metric preselection record (or revised
  selection) before any new build/run; its first git-add time must precede the first log/result
  commit of the new build, verified by `verify_preregistration_chronology.py`.
