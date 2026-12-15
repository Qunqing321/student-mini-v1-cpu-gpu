set db [odb::dbDatabase_create]
odb::read_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.oldoutward.odb
set chip [$db getChip]
set block [$chip getBlock]
set net [$block findNet net17509]
set wire [$net getWire]
if {$wire ne "NULL"} { odb::dbWire_destroy $wire; puts "WIRE_DESTROYED" }
$net clearGuides
puts "GUIDES_CLEARED"
set tech [$db getTech]
foreach lname {met1 met2 met3} {
  set layer [$tech findLayer $lname]
  odb::dbObstruction_create $block $layer 2318000 1997720 2323000 2276460
  puts "OBS $lname strip"
}
odb::write_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.strip.odb
puts "STUDENT_MINI_STRIP_WRITTEN"
exit
