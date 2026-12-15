#!/usr/bin/env bash
set -u
B=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-boundary/79a313736ae169f5f5def856c037d6ac7476a0dec4a9e2eec5be1ddc612bd875/mini_Vortex/src
grep -n -i 'attr' "$B/VX_lsu_unit.sv" "$B/VX_lsu_slice.sv" "$B/VX_lsu_scheduler.sv" | head -40
echo ===
grep -rn 'STACK_WINDOW_BOTTOM\|STACK_WINDOW_TOP' "$B" | head -20
echo ===
grep -rn 'attr' "$B/VX_execute.sv" | head -20
