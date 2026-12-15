set db [odb::dbDatabase_create]
odb::read_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_1_grt.oldoutward.odb
set block [[$db getChip] getBlock]
set net [$block findNet net17509]
set mx0 2234210
set my0 1997720
set mx1 2850390
set my1 2277080
set i 0
set hit 0
foreach g [$net getGuides] {
  set b [$g getBox]
  set x0 [$b xMin]; set y0 [$b yMin]; set x1 [$b xMax]; set y1 [$b yMax]
  set lname [[$g getLayer] getName]
  incr i
  if {$x1 >= $mx0 && $x0 <= $mx1 && $y1 >= $my0 && $y0 <= $my1} {
    incr hit
    puts "HIT guide $i layer $lname box $x0 $y0 $x1 $y1"
  }
}
puts "total guides $i hits $hit"
# print a few guides near macro
set k 0
foreach g [$net getGuides] {
  set b [$g getBox]
  set x0 [$b xMin]; set y0 [$b yMin]; set x1 [$b xMax]; set y1 [$b yMax]
  if {$x1 > 2200000 && $x0 < 2900000} {
    incr k
    if {$k <= 10} { puts "NEAR $k [[$g getLayer] getName] $x0 $y0 $x1 $y1" }
  }
}
exit
