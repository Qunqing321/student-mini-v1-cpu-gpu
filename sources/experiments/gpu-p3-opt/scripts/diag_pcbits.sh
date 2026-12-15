#!/usr/bin/env bash
set -u
B=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-boundary/79a313736ae169f5f5def856c037d6ac7476a0dec4a9e2eec5be1ddc612bd875/mini_Vortex/src
grep -rn 'PC_BITS' "$B/VX_gpu_pkg.sv" | head -10
grep -rn 'PC_BITS' "$B"/*.sv | head -20
echo ===
grep -n 'schedule_if_t\|typedef struct.*schedule' "$B/VX_schedule_if.sv" "$B/VX_gpu_pkg.sv" 2>/dev/null | head
sed -n '1,80p' "$B/VX_schedule_if.sv"
