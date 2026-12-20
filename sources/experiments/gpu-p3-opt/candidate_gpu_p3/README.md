# GPU P3 software candidate staging package (`GPU-P3-A1-fast-rne-route-zero`)

Status: **PROMOTE** (latest 2026-12-19 official latency-2 evidence; all gates closed).
This directory is a staging copy of the candidate and re-sign-off evidence produced in
`D:\student-mini-v1-gpu-resign`; the central baseline `release.json` / `data/candidates.json`
are intentionally left untouched.

## Latest results at a glance (2026-12-19)

- **Status:** `PROMOTE`; `release-entry.json`, `results.json`, `version_binding.json` bound.
- **Full 1000-record ablation:** 4 single-define variants each **1000/1000 exact**:
  `scale_only` +13.165%, `q22_only` +6.384%, `route_only` +2.415%,
  `runtime_inline` +0.128%; final candidate +25.741% (P3 +86.269%).
  Evidence: `evidence/ablation_full_summary/summary.json` (+`.jsonl`/`.csv`).
- **Measured SAIF power trade-off subset:** ordinal 660 (base/scale_only/q22_only/
  runtime_inline/cand) and route-zero 710 (base/route_only/cand), q0..q3 blocks,
  8/8 exact: `evidence/variant_power/subset_power_summary.json`.
- **Official 1000×2 gate replay:** baseline 1000/1000 + candidate 1000/1000 = 2000/2000 exact.
- **A2.4 protocol MINI-31/32/33 (90 records):** baseline RTL / candidate RTL / baseline routed / candidate routed each **90/90 PASS**; routed traces replayed cycle-exact on official latency-2 routed program (`report/measurements/a24_gpu_protocol_qualification.json`, `report/logs/gpu_protocol_a24/`, 0 mismatches/0 races).
- **Nano gate replay:** 12/12 exact; RTL 12/12 exact (+39.68% geo cycles).
- **Full-chip STA:** setup +0.020 ns / hold +0.055 ns, TNS 0, DRC 0, antenna 0.
- **Raw evidence:** `evidence/raw/` — per-record RTL board/Nano records+logs (board records now store ordinal, case_id, operator, seed, input_sha256; Nano records store seed=null with training_seed=1/seed_note and input_sha256/input_image_sha256), plus per-trace gate replay raw outputs `evidence/raw/gate_full_replay/{base,cand}-XXXX/{replay_record.json,gatesim.json,gatesim.log}` (2000 traces) and `evidence/raw/nano_gate_full/q00..q11/...` (12 questions); `results.json` summary now names `geometric_mean_speedup` = 1.257410 (checklist D.1 headline) separately from `arithmetic_mean_speedup` = 1.403259 (secondary arithmetic mean).
  **logs:** `evidence/logs/` (`official_reproduce_20261219.log` EXIT=0, original
  `production_full_replay.log` 2000/2000, `production_nano_full.log` 12/12 skipped=0,
  power logs, `activity_lat2_traces_complete_summary.json` 2000/2000);
  **scripts:** `scripts/` (532 files); one-click: `one_click_reproduce_gpu.sh`
  and repository-root `reproduce_latest.sh`.
- **A3.2 disclosure:** `root5` returned the weather template `我无法获知实时天气。` for `根号5` — answer is off-topic; per checklist A3.2 = **0/1** (A3.3/A3.4 remain supported).
- **Verify:** `python verify_staging.py` (11,367 files) and
  `python scripts/verify_gpu_deliverables_staged.py` (83/83 checks).
- **Offline full-chain bundle (shipped in-tree as 9 parts):** `scripts/gpu_offline_bundle.py`
  (`pack|verify|hydrate`) and `evidence/offline_bundle/workspace_bundle_manifest.json`;
  the archive `evidence/offline_bundle/gpu_official_latency2_workspace_bundle.tar.gz`
  (759,102,796 bytes, SHA-256 `a8b8524c9cf77b871b92f26eed337e1f94126be8f77dbf1c652ed1673d6d2166`,
  `verify` PASS) is transported as nine tracked parts under
  `evidence/offline_bundle/parts/gpu_official_latency2_workspace_bundle.tar.gz.part00..08`
  (each <= 90,000,000 bytes) and is reassembled automatically by `gpu_offline_bundle.py ensure` /
  `one_click_reproduce_gpu.sh --full` / `reproduce_latest.sh --full`. The `.gitignore` entry excludes
  only the reassembled archive from being committed twice. `bash one_click_reproduce_gpu.sh --full --bundle <tar.gz>`
  (or `GPU_FINAL_VIEW_BUNDLE=...`) hydrates the minimal final-view/workspace overlay into the canonical
  workspace if absent and then runs the official latency-2 chain. See `report/GPU_REPORT.md` §1.3.
- **B2.1/B2.2 supplementary prospective preregistration (2026-12-20):** `evidence/b2_preregistration/`
  and `B2_PREDICTION_CHRONOLOGY.md` document a new committed-before-run prediction for
  `FAST_SCALE + P3_ROUTE_ZERO` (5 RTL records, 5/5 golden exact, sample geomean 1.912305x vs predicted
  1.920185x; strict ranges 2/5 inside, 3/5 falsified with data-supported layout explanation).
- **Future-change preregistration template (B2.1 / D.4, no backdating):** copy
  `evidence/b2_preregistration/preregistration_template.md` / `.json` to
  `prereg_<change_id>_<date>.{md,json}` and commit the completed formula, P3 full-session primary
  metric, three-time numeric predictions, conditions and correctness predicate **before** build/run.
  The completed prospective docs/evidence-only example is `next_revision_prereg_20261220.{md,json}`
  with `primary_metric_prospective_20261220.md`; neither backdates the original 2026-12-15 change.

## Path convention

All evidence citations point to staged package paths (`evidence/...`, `report/...`). Paths under `work/...` appear only in the offline-bundle/hydration instructions and denote paths inside the hydrated official workspace; see `report/GPU_REPORT.md` §1.3 and `evidence/offline_bundle/README.md`.

## Contents

- `report/GPU_REPORT.md` — full GPU re-sign-off and P3 optimization report (2026-12-19
  official latency-2 section at top; old latency-3/ECO-view results archived as history).
- `report/SIGNOFF.md`, `report/STATUS.md` — physical/timing/power sign-off and status.
- `report/measurements/a24_gpu_protocol_qualification.json`, `report/logs/gpu_protocol_a24/` — A2.4 four-place protocol qualification (90 records × 4 locations) and raw completion/gate replay evidence.
- `report/SIGNOFF_HISTORY.md`, `report/STATUS_HISTORY.md` — superseded history.
- `source/` — software-only candidate device sources (`student_mini.cu`, `platform_full.cu`,
  `student_mini_native_nano.c`, headers). Hardware/netlist unchanged.
- `evidence/` — copied measured summaries: 1000-record RTL boards, Nano SimX/RTL/gate
  summaries, hand calculations (q1 legacy method check + current q2), Elmore checks,
  format/config transfer and controlled new-format experiment, bottleneck closure,
  ablation cost trade-off, open-question records/gate replay, full-chip power.
- `evidence/official_latency2_evidence/` — latest 2026-12-19 final-view route/STA
  completions, full-chip STA report/log/SDC, full 1000×2 gate replay summary and
  engine validation, full 12/12 Nano gate replay, block/top/full-chip power.
- `version_binding.json` — hardware/final-view/fatbin hashes, model/model-card and PTQ
  checkpoint hashes, test-vector hashes, toolchain/engine versions.
- `release-entry.json` — candidate promotion record (`PROMOTE`) with all gates true.
- `B2_PREDICTION_CHRONOLOGY.md` — B2.1 prediction formula/measurements, preserved artifact
  timestamps and explicit no-timestamped-prereg disclosure.
- `D4_PRIMARY_METRIC.md` — D4 primary metric selection (P3 full-session) and all three
  required Nano times, with explicit disclosure of no separate timestamped pre-file.
- `evidence/logs/cleanroom_check.log`, `evidence/logs/reproduce_verify.log` — actual
  `cleanroom_bootstrap.sh check` (PASS) and `reproduce_gpu_optimization.sh verify`
  (83/83 checks + host 1000/1000 + rebuild) run logs.
- `results.json` — staged summary, gates, latest-update metrics and disclosures.
- `evidence_manifest.json` — source paths, bytes and SHA-256 for every staged file.
- `verify_staging.py` — verifies manifest, promotion status/gates, version binding,
  run logs and key evidence numbers.

## Measured highlights

- Matched local RTL boards: baseline 1000/1000, candidate 1000/1000 exact; geometric-mean
  cycle speedup **1.25741x (+25.74%)**, P3 **1.86269x (+86.27%)**; 20 records slower by
  0.19%–0.66% (max +0.661%), 0 records > +5%.
- Official latency-2 gate replay: baseline **1000/1000** + candidate **1000/1000** =
  **2000/2000 exact**, 0 mismatched cycles, 0 races; 284,412,526 cycles / 284,396,526
  checked; engine cross-validated 33/33 against reference `gatesim`.
- A2.4 protocol: MINI-31 backpressure / MINI-32 hold / MINI-33 reset-recovery each 30
  records across counter classes 0/4/7; baseline/candidate RTL 90/90 and baseline/candidate
  routed 90/90 exact (routed checked cycles 18,928,700 / 12,863,513, 0 mismatches, 0 races).
- Nano: RTL 12/12 exact, geometric-mean cycle speedup **+39.68%**; gate-level **12/12
  exact** (0 mismatches/0 races, 95,290,216 cycles); q00 RTL primary full-session
  **+40.31%**, first token +50.68%, per-token +30.90%.
- Physical/timing: top+q0..q3 `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`, DRC 0, antenna 0;
  full-chip 10 ns STA **setup WNS +0.020 ns / hold WNS +0.055 ns**, TNS 0
  (`GPU_FULLCHIP_SIGNOFF_PASS`).
- Power (official latency-2 final views, 30 candidate workloads): q0..q3 blocks average
  1004.229098 mW / 30.611542 mJ; top/glue 1.208588 mW / 0.036841 mJ; full-chip average
  **1005.437686 mW** / **30.648382 mJ**. Paired seed-01 (3 workloads): average power
  +0.029%, total energy -24.498%, equal-weight mean energy -17.184%.
- Open questions `root5` / `tomorrow_weather`: RTL and post-route gate replay exact
  (see `evidence/nano_open_questions/open_question_gate_summary.json`).

## Disclosed boundaries

1. Power measured on 30 candidate workloads + 3 paired seed-01 baseline/candidate
   workloads, not all 1000; OpenRAM SRAM `internal_power` excluded (macro leakage and
   pin capacitance retained).
2. Compact replay engines `gatesim_fast2`/`gatesim_fast3` validated 33/33 against the
   reference engine and omit SAIF/toggle counters; `gatesim_fast3` read-before-write
   scheduling applies only to same-macro same-address same-edge conflicts needed by
   Nano traces.
3. Full memory-request counters for the candidate board not measured (output word count
   unchanged; instruction fetch reduced disclosed via instruction counts).
4. Old Dec-15 latency-3 / old physical-view results are historical diagnostics only.

Verify with:

```bash
python verify_staging.py
python scripts/verify_gpu_deliverables_staged.py
bash one_click_reproduce_gpu.sh              # auto: full official EDA chain when workspace/bundle present, else staged manifest/raw/seed/83-check verification
bash one_click_reproduce_gpu.sh --full-check # + cleanroom tools/inputs/final-view check
bash one_click_reproduce_gpu.sh --full       # + full official EDA chain from GPU_WORKSPACE/canonical workspace
# or from repo root: bash reproduce_latest.sh --full-check / --full
```

## Added 2026-12-19 closure evidence

- `evidence/ablation_full_summary/{summary.json,ablation.jsonl,ablation.csv}` — full
  1000-record single-define ablation for `scale_only` / `q22_only` / `route_only` /
  `runtime_inline` plus final candidate; every variant **1000/1000 exact**; all-1000
  geometric gains +13.165% / +6.384% / +2.415% / +0.128%, final candidate +25.741%.
- `evidence/variant_power/subset_power_summary.json` — measured reference-gatesim SAIF
  block power/energy on q0..q3 final views for representative workloads: ordinal 660
  (base, scale_only, q22_only, runtime_inline, cand) and ordinal 710 route-zero
  (base, route_only, cand); 0 mismatches/0 races; OpenRAM internal_power excluded.
- `evidence/logs/` — `official_reproduce_20261219.log` (`EXIT=0`, 83 checks),
  original from-scratch `production_full_replay.log` (2000/2000 exact),
  `production_nano_full.log` (12/12 exact, skipped=0), production power logs and
  `activity_lat2_traces_complete_summary.json` (2000/2000 complete/golden-matched).
- `evidence/raw/` — raw per-record RTL board/Nano records and logs (4123 files);
  `scripts/` — full helper script archive; `one_click_reproduce_gpu.sh` and repository-root
  `reproduce_latest.sh` — staged one-click verification entries.
- **Full one-click chain run (2026-12-20):** repository-root `bash reproduce_latest.sh --full`
  completed CPU reproduction + cleanroom environment check + GPU official latency-2 1/9–9/9
  + 83/83 checks with `ALL LATEST CPU+GPU CHECKS PASSED (reproduce_latest.sh).`, `EXIT=0`;
  log `sources/experiments/p3-opt/candidate_nano_sw/report/logs/reproduce_latest_full_20261220.log`.
  Reproducibility fixes: `reproduce_gpu_optimization.sh` passes `--out "$LAT2_BASE"` to
  `compile_planA_gate_sim.py`, `student_mini_gate_power.py` overwrites `compile.log`,
  and `run_lat2_power30.py` reuses completed `power.json + annotation.rpt` results.
