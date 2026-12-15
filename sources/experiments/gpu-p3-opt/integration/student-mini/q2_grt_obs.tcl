set db [odb::dbDatabase_create]
odb::read_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_1_grt.oldoutward.odb
set block [[$db getChip] getBlock]
puts "block [$block getName]"
set found 0
foreach inst [$block getInsts] {
  if {[string match *tag_store*dp_ram_asic*g_vortex_dp_80x64_w4.u_macro [$inst getName]]} {
    incr found
    set m [$inst getMaster]
    puts "INST [$inst getName] loc [$inst getLocation]"
    puts "  OBS [llength [$m getObstructions]]"
    set net [$block findNet net17509]
    puts "  net17509 guides [llength [$net getGuides]]"
    set i 0
    foreach g [$net getGuides] {
      incr i
      if {$i > 6} break
      puts "    guide layer [[$g getLayer] getName] box [$g getBox]"
    }
  }
}
puts "found $found"
set net [$block findNet net17509]
if {$net ne "NULL"} {
  puts "net17509 exists, iterms [llength [$net getITerms]]"
}
exit
