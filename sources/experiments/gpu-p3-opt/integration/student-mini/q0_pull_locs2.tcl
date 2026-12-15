set db [odb::dbDatabase_create]
odb::read_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-pull-q0/3_3_place_gp.odb
set block [[$db getChip] getBlock]
set n 0; set near 0; set minx 999999999; set maxx 0
foreach inst [$block getInsts] {
  set name [$inst getName]
  if {[string first "core_rsp_queue" $name] >= 0} {
    incr n
    lassign [$inst getLocation] x y
    if {$x < $minx} { set minx $x }
    if {$x > $maxx} { set maxx $x }
    if {$x < 1500000} { incr near }
    if {[string match "*buffer_r*39*" $name] || [string match "*buffer_r*11*" $name] || [string match "*data_out_r*45*" $name]} {
      puts "CRIT $name $x $y"
    }
  }
}
puts "queue insts $n near_left=$near minx=$minx maxx=$maxx"
exit
