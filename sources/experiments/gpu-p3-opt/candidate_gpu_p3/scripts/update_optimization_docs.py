#!/usr/bin/env python3
"""Rewrite the appended GPU optimization sections in SIGNOFF.md and STATUS.md cleanly."""
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')

SIGNOFF_SECTION = r'''
## GPU software optimization candidate (2026-12-15)

Source-only candidate `GPU-P3-A1-fast-rne-route-zero` is in
`candidate/gpu-p3/` (`student_mini.cu`, `platform_full.cu`,
`student_mini_native_nano.c`).  It enables exact fast RNE primitives
(`COURSE_PROMOTION_GPU_FAST_RNE=1`, split into FAST_SCALE/FAST_Q22) and the
P3 `route == 0.0f` 16-word zero early exit (`COURSE_PROMOTION_P3_ROUTE_ZERO=1`).
The candidate is device software only; final physical views, DEF, SPEF, SDC and
netlist are unchanged, so the physical route/DRC/antenna and full-chip STA
sign-off above remain the applicable hardware sign-off (no new hardware ECO).
Candidate device fatbin SHA-256: `6340f02944c7a7a06e0b9fe48cafbd42cceddca27a6d5babef2ea3d6757b9d5b`.

Correctness/performance measured in this isolated tree:
- Host functional verifier 1000/1000 exact (supporting only).
- Candidate RTL board: 1000/1000 exact vs frozen golden (5 transient `exit -11`
  simulator process failures at ordinals 19, 276, 453, 613, 736 were rerun and
  passed; no missing records).
- Baseline local rebuilt RTL board: 1000/1000 exact (4 transient `exit -11`
  failures at ordinals 123, 410, 476, 742 were rerun and passed;
  `work/optimization/board_baseline`, `summary_full/`).
- Nano SimX 12/12 exact tokens/full BF16 state; geometric-mean cycles +39.48%.
- Nano RTL full 12 frozen questions: **12/12 exact** tokens/state, geometric
  cycle speedup 1.396825x (+39.68%), total 132,751,799 -> 95,244,669 cycles.
  Nano q00 timing split with identical mcycle instrumentation: full-session
  6,671,159 -> 4,754,659 cycles (1.4031x, +40.31%), first-token 3,652,275 ->
  2,423,879 (1.5068x, +50.68%), mean inter-token 970,739 -> 741,614
  (1.3090x, +30.90%).  Evidence:
  `work/optimization/nano_rtl_summary.json`, `nano_rtl_q00_summary.json`,
  `nano_rtl_{baseline,candidate}/`.

Optimization result (matched local RTL, 1000 records, all exact):
all-operator geometric-mean cycle speedup **1.25741x (+25.74%)** (P1 1.02513x
/+2.51%, P2 1.04694x/+4.69%, P3 1.86269x/+86.27%; valid-OK only 1.34400x
/+34.40%); total cycles 164,373,973 -> 113,215,110 (1.45187x); no record
regressed >5% (max slowdown +0.661%, 20 scale-max records; P3 all faster).
Ablation over matched 52-record subset (all 52 exact per variant): scale_only
+17.73% all/+37.79% P3, q22_only +9.36%/+22.21%, route_only +4.75%/+11.07%,
runtime_inline +0.15%/+0.29% (rejected); final candidate +38.60%/+100.22% on
that stratified subset.  Evidence: `work/optimization/summary_full/`,
`work/optimization/ablation_summary/`, `GPU_REPORT.md`.

Post-route gate-level replay and candidate block power (2026-12-15 update):
- Root causes found and documented in `work/optimization/GATE_REPLAY_ROOT_CAUSE.md`:
  this top-netlist defect qualifies the earlier top-level "final ECO views
  PASS" statement for top-port completeness/full-top gate simulation/top power;
  the q0..q3 routed block views, DRC/antenna results and recorded STA path
  margins remain as reported.  (1) top physical netlist lost all 13,498
  `top_port_buf` cells because `scripts/buffer_top_ports.py:89` used `.Y`
  instead of Liberty pin `.X`; synthesis log has
  the 1000-message-capped `STA-0201 ... port Y not found` warnings and removed
  13,499 instances / 6,687 nets; final top has 0 `top_port_buf`/0 `buf_2`, while
  corrected logical top has 13,498 `.X` buffers and the fixed gatesim program has
  0 undriven nets (broken final top program: 6,773 undriven nets).
  (2) physical q2 icache has the latency-3 `PIPE_EX=1` stage
  (`bank.g_bubble_occ.commit_valid`=7, `bank.g_fill_inflight.fill_busy`=5;
  q0/q1/q3=0; pre-route q2 already 7/5) while official `project-banked.v` has
  `_param_ABA75_LATENCY=2`; rebuilt copy
  `work/optimization/gpu-macro-boundary-lat3/project-banked.v` changes only that
  one byte.
- Rebuilt latency-3 activity RTL baseline outputs/cycles match frozen golden
  exactly on ordinals 0/330/660/710 (cycles 104,582 / 112,569 / 211,720 /
  368,795); baseline window durations match packaged power-30 p1/p2/p3-seed01
  SAIF durations (108,003 / 115,990 / 215,091 cycles).
- 8/8 baseline+candidate gate replays on fixed logical top + final routed
  q0..q3 blocks are exact (0 mismatched cycles, 0 races): base/cand checked
  cycles 108,003/106,066, 115,990/114,074, 215,091/109,928, 372,166/33,370;
  candidate outputs exact on all 4.  In addition, all 30 candidate gate
  replays on the 30 packaged power workloads are exact (0 mismatches, 0 races,
  outputs match golden).
- Candidate q0..q3 block power measured with extracted gatesim SAIF at 100.0%
  pin annotation (0 unannotated) on final routed ODB/SDC/SPEF.  For the 30
  packaged power workloads: total block energy 51.819608 -> 38.962494 mJ
  (-24.811%), equal-weight mean per-workload energy delta -17.483% (range
  -48.956% to -1.694%), mean block power 1178.764 -> 1178.696 mW (-0.006%,
  per-workload range -0.053% to +0.086%).  Extra 4-workload set including the
  P3 route-zero stress ordinal 710: total block energy 9.558912 -> 4.282979 mJ
  (-55.194%), mean block power 1178.312 -> 1178.064 mW (-0.021%), energy
  deltas -1.798% / -1.662% / -48.839% / -91.049%.  Baseline gate replay
  matches packaged `work/power-30` block sums within 0.043% on the three
  matching seed-01 workloads.  Cross-check: earlier local latency-2 boards
  differed from packaged cycles by the latency mismatch, not OpenRAM; rebuilt
  latency-3 reproduces packaged cycles exactly.

Remaining HOLDs after optimization: full 1000-record x2 post-route netlist
replay, official latency-2 boundary vs physical latency-3 q2 equivalence,
top-level physical power/full-top gate simulation (missing top_port_buf cells;
top physical rebuild required), and gate-level Nano replay.  Evidence:
`work/optimization/gate_power_evidence.json`,
`work/optimization/candidate_power_30/summary.json`,
`GATE_REPLAY_ROOT_CAUSE.md`, `work/optimization/evidence.json`; report:
`GPU_REPORT.md`.
'''

STATUS_SECTION = r'''
## GPU P3 optimization update (2026-12-15)

- Candidate `GPU-P3-A1-fast-rne-route-zero` (`candidate/gpu-p3/`): software-only
  exact fast-RNE + P3 route-zero early exit; final physical views and hardware
  sign-off reused unchanged (setup +0.048 ns / hold +0.022 ns, DRC 0, antenna 0).
- Candidate RTL board 1000/1000 exact vs golden; baseline local rebuilt RTL
  board 1000/1000 exact; all transient simulator `exit -11` records were
  removed and rerun complete (`work/optimization/board_baseline`,
  `board_candidate_p3fast`, `summary_full/`).
- Nano SimX 12/12 exact, geometric cycles 1.3948x (+39.48%); full RTL Nano
  12/12 exact, geometric cycles 1.396825x (+39.68%), total 132,751,799 ->
  95,244,669 cycles; q00 RTL timing split exact: full-session +40.31%,
  first-token +50.68%, per-token +30.90%
  (`work/optimization/nano_rtl_summary.json`, `nano_rtl_q00_summary.json`,
  `nano_simx_summary.json`).
- Full RTL operator result (1000/1000 exact both, matched local baseline):
  geo all 1.25741x (+25.74%); P1 1.02513x (+2.51%), P2 1.04694x (+4.69%),
  P3 1.86269x (+86.27%); valid-OK all 1.34400x (+34.40%); 0 regressions >5%
  (max slowdown +0.661% on 20 scale-max records); total cycles 164,373,973 ->
  113,215,110.  Evidence: `work/optimization/summary_full/`.
- Ablation attribution (52-record subset, all exact): scale_only +17.73%
  all/+37.79% P3; q22_only +9.36%/+22.21%; route_only +4.75%/+11.07%;
  runtime_inline +0.15%/+0.29% (rejected); final candidate +38.60%/+100.22%
  on subset.  Evidence: `work/optimization/ablation_summary/`.
- Gate replay/power recovery (2026-12-15): found and documented two physical
  build defects (top-netlist defect qualifies earlier top-level final-view/gate
  claims; block views and recorded STA margins remain): top netlist lost all
  13,498 `top_port_buf` cells (`scripts/buffer_top_ports.py:89` `.Y` vs Liberty
  `.X`; 1000 capped STA-0201 warnings, 13,499 instances/6,687 nets
  removed; final top 0 buffers, fixed logical top 13,498 `.X`, fixed gatesim
  0 undriven nets vs broken 6,773); physical q2 icache has latency-3
  `PIPE_EX=1` cells (g_bubble_occ.commit_valid=7, g_fill_inflight.fill_busy=5;
  q0/q1/q3=0; pre-route q2 same) while official boundary is latency-2.
  Rebuilt latency-3 boundary changes one byte; latency-3 baseline reproduces
  golden cycles exactly (104,582 / 112,569 / 211,720 / 368,795) and packaged
  SAIF durations (108,003 / 115,990 / 215,091 cycles).
- 8/8 baseline+candidate gate replays exact (ordinals 0/330/660/710) plus
  30/30 candidate gate replays exact on the 30 packaged power workloads, on
  fixed logical top + final routed q0..q3 blocks: 0 mismatches, 0 races,
  outputs match golden, 100% pin annotation.  Candidate q0..q3 30-workload
  block power: total energy 51.819608 -> 38.962494 mJ (-24.811%), equal-weight
  mean per-workload energy delta -17.483% (range -48.956% to -1.694%), mean
  block power 1178.764 -> 1178.696 mW (-0.006%, range -0.053% to +0.086%).
  Baseline comparator is packaged `work/power-30` final-view block power
  (seed-01 gate replay validation matches within 0.043%).  Four-workload
  extra P3 route-zero stress result remains in
  `work/optimization/gate_power_evidence.json`.
- Remaining HOLDs: full 1000x2 post-route netlist replay; official latency-2
  vs physical latency-3 q2 equivalence; top-level power/full-top gate sim
  (missing top buffers, top physical rebuild needed); gate-level Nano replay.
  See `GPU_REPORT.md`, `work/optimization/gate_power_evidence.json`,
  `work/optimization/candidate_power_30/summary.json`, and
  `work/optimization/evidence.json`.
'''


def rewrite(path, marker, section):
    text = path.read_text(encoding='utf-8')
    pos = text.find(marker)
    if pos >= 0:
        text = text[:pos]
    if text and not text.endswith('\n'):
        text += '\n'
    path.write_text(text + section.lstrip('\n'), encoding='utf-8')
    print('updated', path)


def main():
    rewrite(R / 'SIGNOFF.md', '## GPU software optimization candidate (2026-12-15)', SIGNOFF_SECTION)
    rewrite(R / 'STATUS.md', '## GPU P3 optimization update (2026-12-15)', STATUS_SECTION)


if __name__ == '__main__':
    main()
