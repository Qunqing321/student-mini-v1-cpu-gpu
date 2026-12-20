#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
D=$R/work/orfs/reports/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_route_drc.nodiodes3.rpt
echo "DRC count: $(grep -c 'violation type' "$D" 2>/dev/null)"
head -8 "$D" 2>/dev/null
echo "== ODB"
ls -lh $R/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.nodiodes3.odb
echo "== net info"
cat > /tmp/q2_info.tcl <<'EOF'
set db [odb::dbDatabase_create]
odb::read_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.nodiodes3.odb
set block [[$db getChip] getBlock]
set net [$block findNet net17509]
puts "NET17509 iterms=[llength [$net getITerms]] wire=[$net getWire] guides=[llength [$net getGuides]]"
exit
EOF
source $R/scripts/env.sh
timeout 900 /home/qunqing/openroad-deb/usr/bin/openroad -exit -no_splash -threads 1 /tmp/q2_info.tcl 2>&1 | tail -3
