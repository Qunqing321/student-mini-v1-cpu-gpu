set db [odb::dbDatabase_create]
odb::read_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.met1obs.odb
set chip [$db getChip]
set block [$chip getBlock]
set net [$block findNet net17509]
puts "NET [$net getName]"
set wire [$net getWire]
puts "WIRE $wire"
if {$wire ne "NULL"} {
  odb::dbWire_destroy $wire
  puts "WIRE_DESTROYED"
}
odb::write_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.obs2.odb
puts "STUDENT_MINI_OBS2_WRITTEN"
exit
