# GPU candidate evidence integration plan (HOLD until gates pass)

This staging package does **not** modify `release.json`, `data/candidates.json`,
or `sources/experiments/p3-opt/candidate_nano_sw/release-entry.json`. Central
promotion remains HOLD.

## What is already staged and verified

- Software-only candidate source + defines (`GPU-P3-A1-fast-rne-route-zero`).
- 1000-record matched local RTL boards (baseline and candidate both exact;
  geo speedup 1.25741x overall, P3 1.86269x).
- Full 12-question Nano SimX and RTL exact comparisons (RTL geo 1.396825x).
- Latest 2026-12-19 **official latency-2** physical reimplementation and
  re-signoff: top/q0..q3 route PASS (DRC 0, antenna 0), full-chip 10 ns STA
  setup +0.020 ns / hold +0.055 ns (`GPU_FULLCHIP_SIGNOFF_PASS`), with
  completions, STA report/log and SDC under
  `evidence/official_latency2_evidence/`.
- Official latency-2 gate-level samples: 30 candidate + 3 baseline exact
  (0 mismatched cycles, 0 races, outputs match golden) under
  `evidence/official_latency2_evidence/gate/`.
- Official latency-2 block power (q0..q3 only): 30 candidate workloads average
  1004.229098 mW, total block energy 30.611542 mJ; paired3 energy -24.498%.
- `evidence_manifest.json` SHA-256 manifest and `verify_staging.py` checker.

## Required before any promotion/release integration

1. **Post-route netlist replay:** complete full official latency-2 1000 x2
   replay on the final routed views (not only 30 candidate + 3 baseline
   samples), and combine with staged RTL evidence for A2 four-place and D.2.
2. **Gate-level Nano:** run full token replay on official latency-2 post-route
   netlist for 12/12 sessions; the q00 6000-cycle prefix is supporting only,
   as are RTL/SimX 12/12.
3. **Top-level/full-chip power:** measure top-level/glue power; current
   block-only evidence must retain its boundary disclosures.
4. **Version/evidence binding:** when integrating, copy final hashes into the
   central candidate/release records only after all gates above pass; update
   central verification scripts and SHA manifests together.

## Historical note

The earlier Dec-15 latency-3 physical views and top-level `top_port_buf`
13,498-cell defect are historical diagnostics, superseded by the 2026-12-19
official latency-2 re-signoff. Do not mix old latency-3 numbers with the
latest latency-2 results.

## Non-claims

- No central release/status change is made by this staging package.
- No full-chip gate-level functional PASS or top-level power PASS is claimed.
- A3.5/D.2 remain HOLD for GPU until full post-route replay and gate-level Nano
  complete; the measured RTL/SimX/block-power results stand as supporting
  evidence with their exact method bounds.
