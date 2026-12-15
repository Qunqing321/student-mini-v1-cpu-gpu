set db [odb::dbDatabase_create]
odb::read_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.oldoutward.odb
set chip [$db getChip]
set block [$chip getBlock]
set net [$block findNet net17509]
set victims {}
foreach it [$net getITerms] {
  set inst [$it getInst]
  set name [$inst getName]
  if {[string match ANTENNA_* $name]} { lappend victims $inst }
}
puts "VICTIMS [llength $victims]"
foreach inst $victims { odb::dbInst_destroy $inst }
set wire [$net getWire]
if {$wire ne "NULL"} { odb::dbWire_destroy $wire }
$net clearGuides
puts "CLEARED"
odb::write_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.nodiodes.odb
puts "STUDENT_MINI_NODIODES_WRITTEN"
exit
