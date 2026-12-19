# GPU P3 software candidate staging package (`GPU-P3-A1-fast-rne-route-zero`)

Status: **HOLD** (staged for evidence integration; central `release.json` /
`data/candidates.json` are intentionally not modified while gates are open).
Latest evidence update: **2026-12-19 official latency-2 full-chip re-signoff**.

This directory is a read-only staging copy of the candidate evidence produced in
`D:\student-mini-v1-gpu-resign` (source workspace). It makes the GPU candidate
and re-sign-off evidence available inside the course repository without
changing any existing baseline or release status:

- `report/GPU_REPORT.md` — full GPU re-sign-off and P3 optimization report
  (latest 2026-12-19 official latency-2 section at top; Dec-15 latency-3
  results kept as historical diagnostics).
- `report/SIGNOFF.md`, `report/STATUS.md` — physical/timing/power sign-off and
  current blockers.
- `source/` — software-only candidate device sources (`student_mini.cu`,
  `platform_full.cu`, `student_mini_native_nano.c`, headers). Hardware is
  unchanged (no RTL/netlist/ISA change).
- `evidence/` — copied measured summary JSONs (1000-record RTL boards, Nano
  SimX/RTL summaries, hand calculations, version/evidence map).
- `evidence/official_latency2_evidence/` — latest 2026-12-19 official
  latency-2 evidence: route/STA completions, full-chip STA report/log, gate
  replay summary for 30 candidate + 3 baseline exact samples, and block power
  summaries.
- `results.json` — staged summary with explicit gates and residual HOLDS.
- `evidence_manifest.json` — source paths, bytes and SHA-256 for every copied
  staging file.
- `verify_staging.py` — verifies the manifest and explicit HOLD gates.

## Measured highlights (from copied evidence)

- Matched local RTL boards: baseline 1000/1000 and candidate 1000/1000 exact
  against frozen golden; geometric-mean cycle speedup **1.25741x (+25.74%)**,
  P3 **1.86269x (+86.27%)**, no record slower than +0.661% (0 > 5% regressions).
- Nano full 12 frozen questions on RTL: 12/12 exact tokens and BF16 state,
  geometric-mean cycle speedup **1.396825x (+39.68%)**; SimX 12/12 exact
  (1.3948x).
- Latest 2026-12-19 official latency-2 physical views: top/q0..q3
  `PLATFORM_PHYSICAL_ROUTE_STAGE_PASS`, DRC 0, antenna 0; full-chip 10 ns STA
  **setup +0.020 ns / hold +0.055 ns**, `GPU_FULLCHIP_SIGNOFF_PASS`.
- Latest official latency-2 gate replay: candidate **30/30** + baseline **3/3**
  exact, 0 mismatched cycles, 0 races, outputs match golden.
- Latest official latency-2 block power (q0..q3 only): 30-workload candidate
  average **1004.229098 mW**, total block energy **30.611542 mJ**; paired3
  energy delta **-24.498%**, power +0.029%; top-level excluded.

## Residual HOLDS (not waived)

1. Official latency-2 final views **full 1000 x2 gate-level replay not run**;
   exact samples are 30 candidate + 3 baseline only and are not a substitute
   for the full netlist replay.
2. **Gate-level Nano full 12-session replay not run**; only q00 first
   6000-cycle prefix exact (`checked=5992`, `mismatched=0`, `races=0`).
   RTL/SimX 12/12 exact are supporting evidence only.
3. Top-level/glue and full-chip total power not measured; block-only q0..q3
   power is reported.
4. Old Dec-15 latency-3 / old physical-view results are historical diagnostics
   superseded by the official latency-2 re-signoff.
5. Central promotion/release remains HOLD; do not mark PROMOTE.
