#!/usr/bin/env bash
set -u
B=/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-boundary/79a313736ae169f5f5def856c037d6ac7476a0dec4a9e2eec5be1ddc612bd875/mini_Vortex/src
echo '--- VX_fetch.sv ---'
sed -n '1,140p' "$B/VX_fetch.sv"
echo '--- search schedule_if pc usage ---'
grep -rn 'schedule_if\.data\[29' "$B" | head
grep -rn 'fetch_addr\|icache_req_addr' "$B/VX_fetch.sv" | head -20
