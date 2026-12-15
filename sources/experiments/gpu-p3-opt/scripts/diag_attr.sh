#!/usr/bin/env bash
set -u
B=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-boundary/79a313736ae169f5f5def856c037d6ac7476a0dec4a9e2eec5be1ddc612bd875/mini_Vortex/src
grep -rn 'local_offs\|LOCAL_OFFS\|is_local\|lmem_base\|LMEM_BASE\|lmem_size' "$B" --include='*.sv' | head -40
echo ===
grep -rn 'mem_attr\|attr' "$B/VX_lsu.sv" 2>/dev/null | head -30
ls "$B" | grep -i lsu
