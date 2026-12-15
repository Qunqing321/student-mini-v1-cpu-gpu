set db [odb::dbDatabase_create]
odb::read_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-pull-q0/3_3_place_gp.odb
set block [[$db getChip] getBlock]
set n 0
foreach inst [$block getInsts] {
  set name [$inst getName]
  if {[string first "core_rsp_queue" $name] >= 0} {
    incr n
    if {[regexp {buffer_r\\?\[39\]} $name] || [regexp {buffer_r\\?\[11\]} $name] || [regexp {data_out_r\\?\[45\]} $name]} {
      lassign [$inst getLocation] x y
      puts "CRIT $name $x $y"
    }
  }
}
puts "queue insts $n"
# macro slice 6
foreach inst [$block getInsts] {
  if {[string match *g_data_slice\\\[6\\\]*u_macro [$inst getName]]} {
    lassign [$inst getLocation] x y
    puts "MACRO6 $x $y"
  }
}
exit
