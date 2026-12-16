# GPU P3 software candidate staging package (`GPU-P3-A1-fast-rne-route-zero`)

Status: **HOLD** (staged for evidence integration; central `release.json` /
`data/candidates.json` are intentionally not modified while gates are open).

This directory is a read-only staging copy of the candidate evidence produced in
`D:\student-mini-v1-gpu-resign` (source workspace). It makes the GPU candidate
and re-sign-off evidence available inside the course repository without
changing any existing baseline or release status:

- `report/GPU_REPORT.md` — full GPU re-sign-off and P3 optimization report.
- `report/SIGNOFF.md`, `report/STATUS.md` — physical/timing/power sign-off and
  current blockers.
- `source/` — software-only candidate device sources (`student_mini.cu`,
  `platform_full.cu`, `student_mini_native_nano.c`, headers). Hardware is
  unchanged (no RTL/netlist/ISA change).
- `evidence/` — copied measured summary JSONs (1000-record RTL boards, Nano
  SimX/RTL summaries, 30-workload candidate block power, gate-power evidence,
  hand calculations, version/evidence map).
- `results.json` — staged summary with explicit gates and residual HOLDS.
- `evidence_manifest.json` — source paths, bytes and SHA-256 for every copied
  staging file.

## Measured highlights (from copied evidence)

- Matched local RTL boards: baseline 1000/1000 and candidate 1000/1000 exact
  against frozen golden; geometric-mean cycle speedup **1.25741x (+25.74%)**,
  P3 **1.86269x (+86.27%)**, no record slower than +0.661% (0 > 5% regressions).
- Nano full 12 frozen questions on RTL: 12/12 exact tokens and BF16 state,
  geometric-mean cycle speedup **1.396825x (+39.68%)**; SimX 12/12 exact
  (1.3948x).
- Candidate gate-level block power on 30 packaged workloads: all 30 candidate
  replays exact (0 mismatched cycles/races, 100% block annotation); block energy
  **51.819608 -> 38.962494 mJ (-24.811%)**, average block power
  **1178.764 -> 1178.696 mW (-0.006%)**, top-level excluded.
- Final promoted physical views: q0..q3/top route DRC 0/antenna 0 and full-chip
  10 ns STA setup +0.048 ns / hold +0.022 ns; baseline final-view 30-workload
  power 1179.81 mW vs 1263.79 packaged baseline (-6.64%).

## Residual HOLDS (not waived)

1. Full 1000 x2 post-route netlist replay and official latency-2 vs physical
   latency-3 q2 equivalence remain HOLD; sample gate replays (8/8
   baseline+candidate spot records plus 30/30 candidate power workloads) are
   exact but are not a substitute for the full netlist replay.
2. Top-level physical netlist lost all 13,498 `top_port_buf` cells due to a
   `.Y` vs `.X` pin-name bug; top-level/full-chip gate power remains HOLD
   (block-only power is measured).
3. Gate-level Nano token replay remains HOLD (RTL and SimX 12/12 exact are
   supporting evidence only).
4. Central promotion/release remains HOLD until these items and the CPU routed
   gate evidence complete; do not mark PROMOTE.
