set db [odb::dbDatabase_create]
odb::read_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.oldoutward.odb
set block [[$db getChip] getBlock]
set net [$block findNet net17509]
set wire [$net getWire]
puts "wire $wire"
foreach m {getBBox getShapes getSegCount getViaCount getTechLayer getLayer getPoints} {
  if {[catch {$wire $m} res]} { puts "$m ERR $res" } else { puts "$m -> $res" }
}
puts "odb wire cmds:"
foreach c [info commands odb::*Wire*] { puts "  $c" }
exit
