set db [odb::dbDatabase_create]
odb::read_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_1_grt.oldoutward.odb
set block [[$db getChip] getBlock]
set net [$block findNet net17509]
puts "GRT net wire [$net getWire]"
set wires [$block getNets]
set count 0
foreach n $wires {
  if {[$n getWire] ne "NULL"} { incr count }
}
puts "nets with wires $count"
exit
