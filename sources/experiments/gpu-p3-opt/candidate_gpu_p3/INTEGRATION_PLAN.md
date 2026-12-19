# GPU candidate evidence integration status

Latest update: **2026-12-19**. Candidate `GPU-P3-A1-fast-rne-route-zero` is staged as
**PROMOTE** with all measured gates closed; central baseline `release.json` /
`data/candidates.json` remain intentionally unchanged (baseline package files).

## Closed gates

1. **Post-route netlist replay**: official latency-2 final-view full 1000×2 gate replay
   baseline 1000/1000 + candidate 1000/1000 = 2000/2000 exact, 0 mismatched cycles,
   0 races, outputs match golden; compact engine cross-validated 33/33 against the
   reference engine. Evidence:
   `evidence/official_latency2_evidence/gate/replay_full_verified_summary.json`,
   `replay_engine_validation.json`.
2. **Gate-level Nano**: full 12/12 questions exact at gate level, 0 mismatches/0 races,
   tokens match RTL 12/12. Evidence:
   `evidence/official_latency2_evidence/nano/nano_verified_summary.json`,
   `evidence/official_latency2_evidence/gate/replay_engine_nano_validation.json`.
3. **Top-level/full-chip power**: top/glue measured on the same 30 candidate workloads
   (average 1.208588 mW; full-chip 1005.437686 mW / 30.648382 mJ; paired3 energy
   -24.498%, power +0.029%). Evidence:
   `evidence/official_latency2_evidence/power/power_fullchip_summary.json`,
   `power_top_summary.json`, `power30_cand_summary.json`.
4. **Version/evidence binding**: `version_binding.json` binds hardware final views,
   candidate source/fatbin, model/model-card + PTQ checkpoint hashes, test vectors,
   toolchain/engines; `evidence_manifest.json` binds every staged file SHA-256;
   `release-entry.json` records PROMOTE and gates; `results.json` updated.

## Verification

```bash
python verify_staging.py
```

## Historical note

The earlier Dec-15 latency-3 physical views, top-port-buffer defect and 30+3 sample-only
replays are historical diagnostics, superseded by the 2026-12-19 official latency-2
re-signoff. Do not mix old latency-3 numbers with the latest latency-2 results.

## Non-claims

- This staging package does not modify central baseline `release.json` or
  `data/candidates.json`.
- Candidate is device-software-only; baseline and candidate share the same official
  latency-2 final routed netlist/DEF/SPEF/SDC; area change is 0.

## Added closure evidence (2026-12-19 late)

- Full 1000-record single-define ablation completed: 4 variants each 1000/1000 exact;
  summary under `evidence/ablation_full_summary/`.
- Measured SAIF block-power trade-off subset (ordinal 660 and route-zero 710) under
  `evidence/variant_power/` and `evidence/cost_tradeoff.json`.
- Original production logs and `official` EXIT=0 log under `evidence/logs/`; staged
  one-click entries `one_click_reproduce_gpu.sh` and root `reproduce_latest.sh`.
- Staged raw per-record evidence under `evidence/raw/`; manifest now binds all staged files.
