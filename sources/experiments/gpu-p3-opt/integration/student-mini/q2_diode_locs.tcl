set db [odb::dbDatabase_create]
odb::read_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.oldoutward.odb
set block [[$db getChip] getBlock]
set net [$block findNet net17509]
set mx0 2234210; set my0 1997720; set mx1 2850390; set my1 2277080
foreach it [$net getITerms] {
  set inst [$it getInst]
  if {[string match ANTENNA_* [$inst getName]]} {
    lassign [$inst getLocation] x y
    set inside [expr {$x >= $mx0 && $x <= $mx1 && $y >= $my0 && $y <= $my1}]
    puts "[$inst getName] $x $y inside=$inside"
  }
}
exit
