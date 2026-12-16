# GPU candidate evidence integration plan (HOLD until gates pass)

This staging package does **not** modify `release.json`, `data/candidates.json`,
or `sources/experiments/p3-opt/candidate_nano_sw/release-entry.json`. Central
promotion remains HOLD.

## What is already staged and verified

- Software-only candidate source + defines (`GPU-P3-A1-fast-rne-route-zero`).
- 1000-record matched local RTL boards (baseline and candidate both exact;
  geo speedup 1.25741x overall, P3 1.86269x).
- Full 12-question Nano SimX and RTL exact comparisons (RTL geo 1.396825x).
- 30-workload candidate gate-level block power (all 30 exact; block energy
  -24.811%, block power -0.006%, q0..q3 only).
- Final physical view route/DRC/antenna and full-chip 10 ns STA setup +0.048 /
  hold +0.022 ns evidence in the copied report/SIGNOFF/STATUS.
- `evidence_manifest.json` SHA-256 manifest and `verify_staging.py` checker.

## Required before any promotion/release integration

1. **Post-route netlist replay:** complete full 1000 x2 replay on final routed
   netlist (not only 8 spot + 30 candidate power workloads), and resolve the
   official latency-2 vs physical latency-3 q2 icache boundary mismatch or
   formally justify the latency-changed equivalence.
2. **Top netlist defect:** rebuild/re-route top with the 13,498 `top_port_buf`
   cells present (`.X` pin) and regenerate top ODB/DEF/SPEF/STA/power; current
   final top netlist cannot support full-top gatesim/power.
3. **Gate-level Nano:** run token replay on post-route netlist (or documented
   equivalent boundary) for 12/12 sessions; RTL/SimX evidence is supporting
   only.
4. **A2 four-place:** combine staged baseline/candidate RTL with final routed
   pre/post records and a single summary; do not mark routed sides PASS until
   rerun.
5. **D.5 full-chip cost:** include top-level power once rebuilt; current
   block-only evidence must retain its boundary disclosures.
6. **Version/evidence binding:** when integrating, copy final hashes into the
   central candidate/release records only after all gates above pass; update
   central verification scripts and SHA manifests together.

## Non-claims

- No central release/status change is made by this staging package.
- No full-chip gate-level functional PASS or top-level power PASS is claimed.
- A3.5/D.2 remain HOLD for GPU until post-route replay and gate-level Nano
  complete; the measured RTL/SimX/block-power results stand as supporting
  evidence with their exact method bounds.
