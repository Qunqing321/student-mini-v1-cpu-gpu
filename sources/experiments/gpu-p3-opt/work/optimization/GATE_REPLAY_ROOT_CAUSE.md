# GPU post-route gate replay, latency mismatch and candidate block power (historical diagnostic, superseded)

> **Historical note (2026-12-19):** this document records the earlier
> 2026-12-15 latency-3 / old-ECO-view diagnostics that were superseded by the
> official latency-2 full-chip re-sign-off.  Current results and conclusions
> are in `GPU_REPORT.md`, `SIGNOFF.md`, `STATUS.md` and
> `work/optimization/official_latency2_evidence/`.  The numbers below are kept
> only for traceability of the old root-cause investigation.

All numbers below are measured in `D:\student-mini-v1-gpu-resign`; protected source/build trees were not modified.

## 1. Why the original post-route gate replay mismatched

Two independent physical build defects were found.

### 1.1 Physical top netlist lost all 13,498 top-port buffers

- `scripts/buffer_top_ports.py:89` wrote top-port `sky130_fd_sc_hd__buf_2` cells using pin `.Y`; the sky130HD liberty pin is `.X` (corrected in `scripts/fix_top_buffer_pins.py`).
- Synthesis log `/mnt/d/student-mini-v1-gpu-resign/work/orfs/logs/sky130hd/vortex_physical_top/student-mini-gpu-final-43082aff9f3673b6/1_synth.log` reports 1000 `STA-0201 ... port Y not found` lines (message cap) and then `Removed 13499 unused instances and 6687 unused nets`.
- Logical netlist `1_2_yosys.v` has 13498 `top_port_buf` cells with `.Y` pins; corrected `1_2_yosys.fixed.v` rewires all 13498 buffers to `.X`.
- The final routed top netlist has 0 `top_port_buf` cells and 0 `buf_2` cells. The physical top ODB/DEF/SPEF never routed those buffers/nets, so top-level physical power and full-top gate simulation cannot be repaired without rebuilding the top physical implementation.
- Replaying on the pin-corrected logical top + final routed blocks gives a gatesim program with nets=712430, elements=583399, flops=126183, macros=37, undriven_nets=0.

### 1.2 Physical q2 icache is latency 3 while the official mapped boundary is latency 2

- Official `/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-macro-boundary/44d8dbca3cea9d0a3d05b3fbfaf75e94a8ce94d40f466d75eb5f850d909b3a47/project-banked.v` has `_param_ABA75_LATENCY = 2` (`PIPE_EX = LATENCY - 2 = 0`).
- Rebuilt `/mnt/d/student-mini-v1-gpu-resign/work/optimization/gpu-macro-boundary-lat3/project-banked.v` changes only that one localparam byte to latency 3 (changed bytes: 1).
- In `VX_cache_bank`, `localparam PIPE_EX = LATENCY - 2`. Latency 3 selects the extra `g_bubble_occ`/`reg_cmt` pipeline stage. Final physical q2 netlist has `bank.g_bubble_occ.commit_valid`=7, `bank.g_fill_inflight.fill_busy`=5, while q0/q1/q3 have 0 of both. Pre-route `work/blocks/q2_UL/block.v` already has the same cells (7 / 5); pre-route gatesim has the same first mismatch at cycle 78, so this is a source/elaboration latency mismatch, not routing/ECO damage.
- Gate replay on latency-2 traces first mismatched at cycle 78, bits 36/194 (`work/optimization/gate_fixed_replay/base2-0000/mismatch.log`). After rebuilding the activity RTL with the latency-3 boundary, all eight replays below are bit-exact.

## 2. Rebuilt latency-3 activity RTL and exact gate replays

Activity build work: `/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-activity-rtl/8601f0862706b87128007f9c45a146344b7cb5b0ad31ca232772d21ef05485c9`; status `GPU_PLATFORM_RTL_BUILD_STAGE_PASS`; boundary `/mnt/d/student-mini-v1-gpu-resign/work/optimization/gpu-macro-boundary-lat3`; functional `/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-fault/ebf84d1fbe2cf1adc75d107c115e777d44c04dd18a089c37c39a72d5ec597350`. Baseline binary sha256 `3304eab9d114f81d060253d9d4d3880ec3366be2559d38d3862c53e7e07a9d73`; candidate binary sha256 `e39a6f934ffc3d4323136e3b2bb1ed0e624139b1c6f2caea838bb588e8cfc526` (candidate kernel binary reused with the rebuilt latency-3 runtime).

| ordinal | workload | base cycles | golden cycles | cand cycles | base/cand outputs golden | base replay checked/mismatch/races | cand replay checked/mismatch/races |
|---:|---|---:|---:|---:|---|---|---|
| 0 | P1-MINI-01 seed 1 | 104582 | 104582 | 102638 | True/True | 108003/0/0 | 106066/0/0 |
| 330 | P2-MINI-01 seed 1 | 112569 | 112569 | 110646 | True/True | 115990/0/0 | 114074/0/0 |
| 660 | P3-MINI-01 seed 1 | 211720 | 211720 | 106565 | True/True | 215091/0/0 | 109928/0/0 |
| 710 | P3-MINI-06 seed 1 | 368795 | 368795 | 30028 | True/True | 372166/0/0 | 33370/0/0 |

Baseline latency-3 cycles equal the frozen golden cycles exactly for all four workloads; window-duration checks vs packaged power-30 SAIFs: 0000 p1-seed01 108003 vs 108003 cycles match=True; 0330 p2-seed01 115990 vs 115990 cycles match=True; 0660 p3-seed01 215091 vs 215091 cycles match=True.

## 3. Candidate block-level activity power (final routed q0..q3 views)

Each full-chip gatesim SAIF is extracted for the four block scopes and annotated on the final routed q0/q1/q2/q3 ODB/SDC/SPEF with OpenROAD `report_power` (sky130HD tt 25 C 1.8 V, 10 ns). Pin annotation is 100.0% on every block/workload (unannotated pins = 0). Top-level power is excluded (see defect 1.1).

| ordinal | base block mW | cand block mW | delta % | base energy mJ | cand energy mJ | energy delta % | cycles speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 1178.214 | 1178.157 | -0.005% | 1.272507 | 1.249624 | -1.798% | 1.0189x |
| 330 | 1178.424 | 1178.300 | -0.010% | 1.366854 | 1.344134 | -1.662% | 1.0174x |
| 660 | 1178.388 | 1179.615 | +0.104% | 2.534606 | 1.296727 | -48.839% | 1.9868x |
| 710 | 1178.223 | 1176.183 | -0.173% | 4.384945 | 0.392492 | -91.049% | 12.2817x |

Four-workload mean block power: baseline 1178.312 mW, candidate 1178.064 mW (-0.021%). Total block energy over the four windows: 9.558912 -> 4.282979 mJ (-55.194%). Minimum block annotation: 100.00%; maximum unannotated pins: 0.

Baseline gate-replay block power vs packaged baseline power-30 records on the three matching seed-01 workloads:

| ordinal | packaged workload | packaged q0..q3 mW | gate replay q0..q3 mW | delta % | packaged top mW |
|---:|---|---:|---:|---:|---:|
| 0 | p1-seed01 | 1178.725 | 1178.214 | -0.043% | 1.050 |
| 330 | p2-seed01 | 1178.918 | 1178.424 | -0.042% | 1.050 |
| 660 | p3-seed01 | 1178.640 | 1178.388 | -0.021% | 1.050 |


### 3.1 30-workload candidate block power (final routed q0..q3 views)

Candidate gatesim replays on the 30 packaged power-train workloads (P1/P2/P3-MINI-01 seeds 1..10; 27 new + 3 reused from section 2) are all exact: outputs match golden = True, replay mismatched cycles = 0, races = 0, min block annotation = 100.00%, max unannotated pins = 0. Baseline comparison uses the packaged final-view block power values in `work/power-30/records.json` (q0..q3 only; top excluded).

| workload | cand cycles | cand block mW | base block mW | power delta | cand energy mJ | base energy mJ | energy delta |
|---|---:|---:|---:|---:|---:|---:|---:|
| p1-seed01 | 102638 | 1178.157 | 1178.725 | -0.048% | 1.249624 | 1.273058 | -1.841% |
| p1-seed02 | 108969 | 1178.250 | 1178.846 | -0.051% | 1.324318 | 1.347821 | -1.744% |
| p1-seed03 | 108969 | 1178.194 | 1178.789 | -0.050% | 1.324255 | 1.347757 | -1.744% |
| p1-seed04 | 110627 | 1178.296 | 1178.903 | -0.052% | 1.343905 | 1.367434 | -1.721% |
| p1-seed05 | 103318 | 1178.160 | 1178.740 | -0.049% | 1.257638 | 1.281090 | -1.831% |
| p1-seed06 | 102666 | 1178.137 | 1178.716 | -0.049% | 1.249933 | 1.273379 | -1.841% |
| p1-seed07 | 108317 | 1178.175 | 1178.770 | -0.050% | 1.316552 | 1.340049 | -1.753% |
| p1-seed08 | 110599 | 1178.226 | 1178.827 | -0.051% | 1.343496 | 1.367014 | -1.720% |
| p1-seed09 | 110301 | 1178.294 | 1178.896 | -0.051% | 1.340062 | 1.363581 | -1.725% |
| p1-seed10 | 109947 | 1178.228 | 1178.834 | -0.051% | 1.335817 | 1.359337 | -1.730% |
| p2-seed01 | 110646 | 1178.300 | 1178.918 | -0.052% | 1.344134 | 1.367427 | -1.703% |
| p2-seed02 | 109994 | 1178.279 | 1178.902 | -0.053% | 1.336428 | 1.359722 | -1.713% |
| p2-seed03 | 102033 | 1178.122 | 1178.702 | -0.049% | 1.242459 | 1.265655 | -1.833% |
| p2-seed04 | 103039 | 1178.190 | 1178.792 | -0.051% | 1.254383 | 1.277610 | -1.818% |
| p2-seed05 | 101735 | 1178.098 | 1178.697 | -0.051% | 1.238924 | 1.262137 | -1.839% |
| p2-seed06 | 109370 | 1178.237 | 1178.843 | -0.051% | 1.329028 | 1.352297 | -1.721% |
| p2-seed07 | 109668 | 1178.219 | 1178.826 | -0.051% | 1.332519 | 1.355791 | -1.716% |
| p2-seed08 | 109994 | 1178.251 | 1178.871 | -0.053% | 1.336396 | 1.359686 | -1.713% |
| p2-seed09 | 111326 | 1178.274 | 1178.894 | -0.053% | 1.352117 | 1.375416 | -1.694% |
| p2-seed10 | 96028 | 1178.037 | 1178.602 | -0.048% | 1.171629 | 1.194773 | -1.937% |
| p3-seed01 | 106565 | 1179.615 | 1178.640 | +0.083% | 1.296727 | 2.535148 | -48.850% |
| p3-seed02 | 106497 | 1179.728 | 1178.715 | +0.086% | 1.296049 | 2.535451 | -48.883% |
| p3-seed03 | 106205 | 1179.658 | 1178.677 | +0.083% | 1.292528 | 2.531929 | -48.951% |
| p3-seed04 | 106253 | 1179.732 | 1178.722 | +0.086% | 1.293175 | 2.532591 | -48.939% |
| p3-seed05 | 106197 | 1179.678 | 1178.684 | +0.084% | 1.292455 | 2.529962 | -48.914% |
| p3-seed06 | 106385 | 1179.646 | 1178.662 | +0.083% | 1.294638 | 2.534961 | -48.929% |
| p3-seed07 | 106253 | 1179.638 | 1178.659 | +0.083% | 1.293072 | 2.531512 | -48.921% |
| p3-seed08 | 106177 | 1179.696 | 1178.689 | +0.085% | 1.292238 | 2.531624 | -48.956% |
| p3-seed09 | 106253 | 1179.739 | 1178.722 | +0.086% | 1.293183 | 2.531648 | -48.919% |
| p3-seed10 | 106401 | 1179.632 | 1178.669 | +0.082% | 1.294811 | 2.533749 | -48.897% |

30-workload mean block power: baseline 1178.764 mW, candidate 1178.696 mW (-0.006%). Total block energy over the 30 windows: 51.819608 -> 38.962494 mJ (-24.811%). Per-workload energy delta range: -48.956% to -1.694% (mean -17.483%); per-workload power delta range: -0.053% to +0.086%. Top-level remains excluded (same physical top defect as section 1.1).

## 4. Remaining HOLDs

- Full 1000-record pre/post post-route netlist replay is still HOLD; exact gate replay covers baseline+candidate on 4 workloads (8 traces) plus candidate on 30 packaged power workloads.
- Official latency-2 boundary project-banked.v disagrees structurally with physical q2 block (icache PIPE_EX=1 latency-3 stage); rebuilt latency-3 boundary matches physical netlist port-exactly on the 8 baseline/candidate traces and all 30 candidate workload traces, but 1000-record official-boundary netlist equivalence remains HOLD.
- Top-level physical power is not measured because the final top ODB/DEF/SPEF lack the 13,498 eliminated top_port_buf cells; candidate block power q0..q3 is measured at 100% pin annotation, excluding top (~1.05 mW in packaged baseline, ~0.09% of chip).
- Candidate block power is measured on 30 packaged power workloads for q0..q3 against the packaged final-view baseline block values; top-level and full-chip total remain excluded without a top physical rebuild.
- Gate-level Nano token replay remains HOLD (full post-route gate harness/replay not run).
