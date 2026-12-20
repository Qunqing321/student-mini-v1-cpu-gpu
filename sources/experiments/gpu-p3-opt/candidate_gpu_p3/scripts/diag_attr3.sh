#!/usr/bin/env bash
set -u
B=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-boundary/79a313736ae169f5f5def856c037d6ac7476a0dec4a9e2eec5be1ddc612bd875/mini_Vortex/src
grep -rn 'attr' "$B/VX_execute.sv" "$B/VX_issue.sv" "$B/VX_dispatch.sv" 2>/dev/null | head -30
echo ===
grep -rn 'MEM_ATTR\|mem_attr' "$B" --include='*.sv' | head -40
