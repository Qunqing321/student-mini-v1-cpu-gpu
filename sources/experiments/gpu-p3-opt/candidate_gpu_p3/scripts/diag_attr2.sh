#!/usr/bin/env bash
set -u
B=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-boundary/79a313736ae169f5f5def856c037d6ac7476a0dec4a9e2eec5be1ddc612bd875/mini_Vortex/src
grep -n 'attr\|local\|LOCAL' "$B/VX_lsu_agu.sv" | head -40
echo ===UNIT===
grep -n 'attr\|local\|LOCAL' "$B/VX_lsu_unit.sv" | head -40
echo ===CORE===
grep -n 'lmem\|local' "$B/VX_core.sv" | head -30
