set db [odb::dbDatabase_create]
odb::read_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.nodiodes2.odb
set block [[$db getChip] getBlock]
set net [$block findNet net17509]
puts "NET17509 iterms=[llength [$net getITerms]] wire=[$net getWire] guides=[llength [$net getGuides]]"
set m 0
foreach inst [$block getInsts] {
  if {[string match *tag_store*dp_ram_asic*g_vortex_dp_80x64_w4.u_macro [$inst getName]]} {
    puts "MACRO OBS [llength [[$inst getMaster] getObstructions]]"
  }
}
exit
