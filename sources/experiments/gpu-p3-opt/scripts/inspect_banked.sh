#!/usr/bin/env bash
P=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-macro-boundary/44d8dbca3cea9d0a3d05b3fbfaf75e94a8ce94d40f466d75eb5f850d909b3a47/project-banked.v
echo "== project-banked sample"
grep -n 'vortex_sp_\|vortex_dp_\|CSB\|WEB\|module' "$P" | head -80
echo "== wrapper"
W=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/shared/rtl/vortex_banked_large_sram_wrappers.sv
grep -n 'module\|CSB\|WEB\|assign\|input\|output' "$W" | head -80
