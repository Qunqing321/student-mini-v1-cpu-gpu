#!/usr/bin/env bash
P=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-macro-boundary/44d8dbca3cea9d0a3d05b3fbfaf75e94a8ce94d40f466d75eb5f850d909b3a47/project-banked.v
echo "== banked counts"
grep -c 'vortex_sp_' "$P"
grep -c 'VX_sp_ram_asic' "$P"
grep -c 'vortex_dp_' "$P"
echo "== first macro instantiation"
grep -n 'vortex_sp_' "$P" | head -5
echo "== context"
N=$(grep -n 'vortex_sp_' "$P" | head -1 | cut -d: -f1)
if [ -n "$N" ]; then sed -n "$((N-30)),$((N+25))p" "$P"; fi
echo "== wrapper module"
sed -n '1,90p' /mnt/d/student-mini-v1-gpu-resign/inputs/sources/shared/rtl/vortex_banked_large_sram_wrappers.sv
