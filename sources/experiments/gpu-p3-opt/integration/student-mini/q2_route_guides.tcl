set db [odb::dbDatabase_create]
odb::read_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.oldoutward.odb
set block [[$db getChip] getBlock]
set net [$block findNet net17509]
set mx0 2234210; set my0 1997720; set mx1 2850390; set my1 2277080
set hit 0
set i 0
foreach g [$net getGuides] {
  set b [$g getBox]
  set x0 [$b xMin]; set y0 [$b yMin]; set x1 [$b xMax]; set y1 [$b yMax]
  incr i
  if {$x1 >= $mx0 && $x0 <= $mx1 && $y1 >= $my0 && $y0 <= $my1} {
    incr hit
    if {$hit <= 10} { puts "HIT $i [[$g getLayer] getName] $x0 $y0 $x1 $y1" }
  }
}
puts "ROUTE guides $i hits $hit"
exit
