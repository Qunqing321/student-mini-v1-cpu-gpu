#!/usr/bin/env bash
# One-command verification/reproduction entry for the GPU P3 optimization package.
# Usage:
#   scripts/reproduce_gpu_optimization.sh verify   # recompute all summaries from evidence
#   scripts/reproduce_gpu_optimization.sh full     # rebuild variants and rerun RTL boards (slow)
set -euo pipefail
R=/mnt/d/student-mini-v1-gpu-resign
MODE=${1:-verify}
cd "$R"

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

python3 scripts/host_verify_candidate.py
python3 scripts/summarize_gpu_optimization.py \
  --baseline work/optimization/board_baseline \
  --candidate work/optimization/board_candidate_p3fast \
  --out work/optimization/summary_full
python3 scripts/summarize_gpu_ablation.py \
  --base-board work/optimization/board_baseline \
  --ablation work/optimization/ablation \
  --ordinals-file work/optimization/ablation_ordinals.txt \
  --out work/optimization/ablation_summary \
  --variants scale_only,q22_only,route_only,runtime_inline
python3 scripts/summarize_nano.py \
  --baseline work/optimization/nano_simx_baseline \
  --candidate work/optimization/nano_simx_candidate \
  --out work/optimization/nano_simx_summary.json
python3 scripts/summarize_nano_rtl.py \
  --baseline work/optimization/nano_timing/baseline_q00_rtl.log \
  --candidate work/optimization/nano_timing/candidate_q00_rtl.log \
  --out work/optimization/nano_rtl_q00_summary.json
python3 scripts/gpu_handcalc.py
python3 scripts/spef_elmore_macro_rdata27.py
python3 scripts/gpu_power_handcalc.py
python3 scripts/build_gpu_optimization_evidence.py
echo "GPU optimization evidence verification complete."
