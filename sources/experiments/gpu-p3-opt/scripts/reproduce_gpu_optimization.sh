#!/usr/bin/env bash
# One-command verification / reproduction entry for the GPU P3 optimization package.
#
# Usage:
#   scripts/reproduce_gpu_optimization.sh env       # check tool/input availability and print versions
#   scripts/reproduce_gpu_optimization.sh verify    # self-contained evidence/doc checks; full checks when inputs exist
#   scripts/reproduce_gpu_optimization.sh full      # rebuild device variants + RTL boards + 52-record ablation (slow)
#   scripts/reproduce_gpu_optimization.sh official  # rerun the official latency-2 chain: STA, activity traces,
#                                                   # gate replay 1000x2 + Nano 12/12, SAIF power, hand calcs, evidence copies
# Clean-room prerequisite/install entry: scripts/cleanroom_bootstrap.sh {check|bootstrap|all}
#
# Clean-room notes (see GPU_REPORT.md section 1.3):
#   * Canonical workspace path expected by the frozen helper scripts:
#       /mnt/d/student-mini-v1-gpu-resign (this tree)
#       /mnt/d/student-mini-v1-cpu-gpu (read-only frozen source/golden records)
#       /mnt/d/open-soc-ai-labs-vortex-tools (Verilator/Vortex host tools)
#     Tools from scripts/env.sh: OpenROAD 26Q2, OpenSTA 3.1.0, Yosys 0.71, ORFS aabf2a39,
#     locked OpenRAM /home/qunqing/openram-locked, sky130A PDK via CIEL.  Third-party
#     Vortex 3.0 / v3.0.1 toolchain is reconstructed by scripts/verify_parts.sh and
#     scripts/assemble_toolchain.sh; upstream install reference: scripts/show_toolchain_install.sh.
#   * External scratch for heavy official artifacts defaults to /mnt/e/planA_gate_lat2_full
#     (override with GPU_LAT2_BASE); Nano RTL traces live under /mnt/e/planA_nano_traces.
#   * 'verify' works in a clean checkout of the deliverables snapshot (no OpenROAD/ORFS
#     or protected source required); extra checks run automatically when the full tree is present.
set -euo pipefail
R="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODE=${1:-verify}
LAT2_BASE="${GPU_LAT2_BASE:-/mnt/e/planA_gate_lat2_full}"
cd "$R"

# Tool paths (kept identical to scripts/env.sh; tolerate a clean checkout without ORFS).
if [ -f "$R/scripts/env.sh" ]; then
  # shellcheck disable=SC1091
  source "$R/scripts/env.sh"
fi
export PYTHONUNBUFFERED=1

TOP_RUN="$R/work/runs/0bd83ac5a5f70e1306ddd7d01a3c11959801083c2fc5115b6f9e8c4e245a1905/completion.json"
Q0_RUN="$R/work/runs/d451f828f1b9c90801d9722a53eb3855a4eda0e236433f8c33dda3e16661818f/completion.json"
Q1_RUN="$R/work/runs/1917caf721293cfc049bed7f9ab9b0adfe22cda3521a6a4afd4cd2c63befd0fa/completion.json"
Q2_RUN="$R/work/runs/8a51a85eff141b9e290d8775ce2aba40466b16c6153a25b7c661b1725e071fe7/completion.json"
Q3_RUN="$R/work/runs/3050f1ae9b32d77f8e353dc5dc5d0d299c11a7252f36f44cef8e9c7888993b33/completion.json"
SRAM_LIBS=(
  "$R/work/macros/out/vortex_dp_80x64_w4/vortex_dp_80x64_w4_TT_1p8V_25C.lib"
  "$R/work/macros/out/vortex_sp_32x1024_w4/vortex_sp_32x1024_w4_TT_1p8V_25C.lib"
  "$R/work/macros/out/vortex_sp_32x256_w1/vortex_sp_32x256_w1_TT_1p8V_25C.lib"
  "$R/work/macros/out/vortex_sp_64x128_w8/vortex_sp_64x128_w8_TT_1p8V_25C.lib"
)

need() {
  local p="$1"
  if [ ! -e "$p" ]; then
    echo "MISSING: $p" >&2
    return 1
  fi
}

check_env() {
  echo "Workspace: $R"
  echo "Python: $(python3 --version 2>&1 || true)"
  echo "g++: $(command -v g++ 2>/dev/null || echo /home/qunqing/cc-bin/g++)"
  for t in "${OPENROAD:-/home/qunqing/openroad-deb/usr/bin/openroad}" \
           "${STA:-/home/qunqing/openroad-deb/usr/bin/sta}" \
           "${YOSYS:-/home/qunqing/oss-cad-suite/bin/yosys}"; do
    if [ -x "$t" ]; then echo "TOOL OK: $t"; else echo "TOOL MISSING (needed only for physical/STA modes): $t"; fi
  done
  if [ -d /mnt/d/open-soc-ai-labs-vortex-tools ]; then
    echo "Vortex tools: /mnt/d/open-soc-ai-labs-vortex-tools (Verilator, LLVM, chipStar, POCL)"
  else
    echo "Vortex tools missing: /mnt/d/open-soc-ai-labs-vortex-tools (needed for RTL/board modes)"
  fi
  need "$R/candidate/gpu-p3/student_mini.cu"
  need "$R/work/optimization/inputs.bin" || true
  need /mnt/d/student-mini-v1-cpu-gpu/data/records/gpu.jsonl || true
  echo "Environment check complete."
}

if [ "$MODE" = "env" ]; then
  check_env
  exit 0
fi

if [ "$MODE" = "official" ]; then
  # Full official latency-2 chain from frozen inputs/final views.  Existing
  # per-trace/per-workload outputs are resumable inside the helper scripts.
  need "$TOP_RUN"; need "$Q0_RUN"; need "$Q1_RUN"; need "$Q2_RUN"; need "$Q3_RUN"
  for lib in "${SRAM_LIBS[@]}"; do need "$lib"; done
  need "$R/scripts/run_lat2_power30.py"
  need "$R/scripts/verify_full_results.py"
  need "$R/scripts/finalize_official_evidence.py"
  need "$R/scripts/run_nano_activity_traces.py"
  mkdir -p "$LAT2_BASE"

  echo "[official 1/9] full-chip 10 ns STA on final top + q0..q3 views"
  python3 scripts/run_student_mini_gpu_fullchip_sta.py --top "$TOP_RUN" \
    --blocks "$Q0_RUN" "$Q1_RUN" "$Q2_RUN" "$Q3_RUN" --sram-libs "${SRAM_LIBS[@]}"

  echo "[official 2/9] compile official latency-2 final-view gate program"
  python3 scripts/compile_planA_gate_sim.py --top "$TOP_RUN" \
    --blocks "$Q0_RUN" "$Q1_RUN" "$Q2_RUN" "$Q3_RUN" --out "$LAT2_BASE/program"

  echo "[official 3/9] build validated compact replay engines (gatesim_fast2 / gatesim_fast3)"
  CXX="$(command -v g++ 2>/dev/null || echo /home/qunqing/cc-bin/g++)"
  if [ ! -x "$LAT2_BASE/gatesim_fast2" ]; then
    "$CXX" -O3 -march=native -std=c++17 -o "$LAT2_BASE/gatesim_fast2" "$R/scripts/gatesim_fast2.cpp"
  fi
  if [ ! -x "$LAT2_BASE/gatesim_fast3" ]; then
    "$CXX" -O3 -march=native -std=c++17 -o "$LAT2_BASE/gatesim_fast3" "$R/scripts/gatesim_fast.cpp"
  fi
  sha256sum "$LAT2_BASE/gatesim_fast2" "$LAT2_BASE/gatesim_fast3"

  echo "[official 4/9] official latency-2 activity RTL port traces (base+cand, 1000 ordinals each)"
  python3 scripts/run_activity_lat2.py --which base --ordinals $(seq 0 999) --workers 8
  python3 scripts/run_activity_lat2.py --which cand --ordinals $(seq 0 999) --workers 8
  if [ -d "$R/inputs/sources/build/student-mini/gpu-activity-rtl" ]; then
    echo "  activity RTL builds are frozen under inputs/sources/build/student-mini/gpu-activity-rtl/{387fb407...,03fa0d72...}"
    echo "  rebuild reference: scripts/build_activity_rtl.sh <functional-boundary-sv> (official boundary 44d8dbca...)"
  fi

  echo "[official 5/9] full 1000x2 gate-level replay with gatesim_fast2"
  python3 scripts/run_full_fast_replays.py --workers 16 --skip-nano

  echo "[official 6/9] Nano 12-question candidate RTL port traces + gatesim_fast3 gate replay"
  python3 scripts/run_nano_activity_traces.py cand 2
  python3 scripts/run_nano_fixed_replays.py --workers 12

  echo "[official 7/9] official latency-2 SAIF block power (30 candidate + paired3) and top/glue power"
  python3 scripts/run_lat2_power30.py --replays "$LAT2_BASE/replays" \
    --out "$LAT2_BASE/power30" --whiches cand
  python3 scripts/run_lat2_power30.py --replays "$LAT2_BASE/replays" \
    --out "$LAT2_BASE/power_paired3" --whiches base cand --ordinals 0 330 660
  python3 scripts/run_lat2_top_power.py --out "$LAT2_BASE/power_top"

  echo "[official 8/9] verify full replay/Nano/power and refresh committed evidence copies"
  python3 scripts/verify_full_results.py
  python3 scripts/finalize_official_evidence.py
  python3 scripts/gpu_power_handcalc.py
  python3 scripts/gpu_handcalc_q2.py
  scripts/run_q2_delay_probe.sh
  python3 scripts/gpu_elmore_q2.py
  python3 scripts/analyze_format_config_transfer.py
  python3 scripts/analyze_c2_bottleneck.py
  python3 scripts/build_gpu_cost_tradeoff.py
  python3 scripts/build_gpu_optimization_evidence.py

  echo "[official 9/9] self-contained deliverable verification"
  python3 scripts/verify_gpu_deliverables.py
  echo "Official latency-2 GPU reproduction complete."
  exit 0
fi

if [ "$MODE" = "full" ]; then
  python3 scripts/make_gpu_variant.py baseline \
    --source inputs/sources/build/student-mini/gpu-platform-rtl/bab05b8d5d89bc7f2799d4a9a6d29a3c4fc0c233e86a7fbab13aa0faa6cfc21f/student_mini.cu
  scripts/build_gpu_variant.sh work/optimization/build/baseline
  python3 scripts/make_gpu_variant.py scale_only --define COURSE_PROMOTION_GPU_FAST_SCALE=1
  scripts/build_gpu_variant.sh work/optimization/build/scale_only
  python3 scripts/make_gpu_variant.py q22_only --define COURSE_PROMOTION_GPU_FAST_Q22=1
  scripts/build_gpu_variant.sh work/optimization/build/q22_only
  python3 scripts/make_gpu_variant.py route_only --define COURSE_PROMOTION_P3_ROUTE_ZERO=1
  scripts/build_gpu_variant.sh work/optimization/build/route_only
  python3 scripts/make_gpu_variant.py runtime_inline --define COURSE_PROMOTION_RUNTIME_INLINE=1
  scripts/build_gpu_variant.sh work/optimization/build/runtime_inline
  python3 scripts/make_gpu_variant.py p3_fast --define COURSE_PROMOTION_GPU_FAST_RNE=1 --define COURSE_PROMOTION_P3_ROUTE_ZERO=1
  scripts/build_gpu_variant.sh work/optimization/build/p3_fast
  python3 scripts/run_gpu_board.py work/optimization/build/baseline --out work/optimization/board_baseline --workers 8
  python3 scripts/run_gpu_board.py work/optimization/build/p3_fast --out work/optimization/board_candidate_p3fast --workers 8
  python3 scripts/run_gpu_ablation.py --variants scale_only,q22_only,route_only,runtime_inline \
    --ordinals-file work/optimization/ablation_ordinals.txt --out work/optimization/ablation --workers 2
fi

# Default / verify path: self-contained evidence and documentation verifier.
python3 scripts/verify_gpu_deliverables.py

# Full-tree checks (only when the complete workspace inputs/mounted views exist).
if [ -f work/optimization/inputs.bin ] && [ -f /mnt/d/student-mini-v1-cpu-gpu/data/records/gpu.jsonl ]; then
  python3 scripts/host_verify_candidate.py
  if [ -f work/optimization/board_baseline/summary.json ] && [ -f work/optimization/board_candidate_p3fast/summary.json ]; then
    python3 scripts/summarize_gpu_optimization.py \
      --baseline work/optimization/board_baseline \
      --candidate work/optimization/board_candidate_p3fast \
      --out work/optimization/summary_full
  fi
fi
if [ -d work/optimization/ablation/scale_only/records ] && [ -d work/optimization/ablation_summary ]; then
  python3 scripts/summarize_gpu_ablation.py \
    --base-board work/optimization/board_baseline \
    --ablation work/optimization/ablation \
    --ordinals-file work/optimization/ablation_ordinals.txt \
    --out work/optimization/ablation_summary \
    --variants scale_only,q22_only,route_only,runtime_inline
  python3 scripts/build_gpu_cost_tradeoff.py
fi
if [ -d work/optimization/nano_simx_baseline ] && [ -d work/optimization/nano_simx_candidate ]; then
  python3 scripts/summarize_nano.py \
    --baseline work/optimization/nano_simx_baseline \
    --candidate work/optimization/nano_simx_candidate \
    --out work/optimization/nano_simx_summary.json
fi
if [ -f work/optimization/nano_timing/baseline_q00_rtl.log ] && [ -f work/optimization/nano_timing/candidate_q00_rtl.log ]; then
  python3 scripts/summarize_nano_rtl.py \
    --baseline work/optimization/nano_timing/baseline_q00_rtl.log \
    --candidate work/optimization/nano_timing/candidate_q00_rtl.log \
    --out work/optimization/nano_rtl_q00_summary.json
fi
if [ -f work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-0bd83ac5a5f70e13/6_final.spef ]; then
  python3 scripts/gpu_handcalc.py
  python3 scripts/spef_elmore_macro_rdata27.py
  python3 scripts/gpu_power_handcalc.py
fi
if [ -f work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-final-9e4cc74b5dbf4d0a/6_final.spef ]; then
  python3 scripts/gpu_handcalc_q2.py
  if [ -f work/optimization/q2_net_endpoint_fields.rpt ]; then
    python3 scripts/gpu_elmore_q2.py
  fi
fi
if [ -f work/optimization/inputs.bin ] && [ -f work/optimization/summary_full/records.json ]; then
  python3 scripts/analyze_format_config_transfer.py
  python3 scripts/analyze_c2_bottleneck.py
fi
if [ -f work/optimization/board_baseline/records/0000-c0.json ] && [ -f work/optimization/summary_full/records.json ]; then
  python3 scripts/build_gpu_optimization_evidence.py
  python3 scripts/build_gpu_cost_tradeoff.py
fi
echo "GPU optimization evidence verification complete."
