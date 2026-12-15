foreach {tag path} {
  shift /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-shift-q0/5_2_route.odb
  timing /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-timing-q0/5_1_grt.odb
} {
  set db [odb::dbDatabase_create]
  if {![file exists $path]} { puts "$tag MISSING $path"; continue }
  odb::read_db $db $path
  set block [[$db getChip] getBlock]
  puts "== $tag =="
  foreach inst [$block getInsts] {
    set name [$inst getName]
    if {[regexp {g_data_slice\[(\d+)\].*g_vortex_sp_64x128_w8.u_macro} $name -> idx]} {
      lassign [$inst getLocation] x y
      puts "MACRO slice$idx $x $y"
    }
    if {[string match *core_rsp_queue*buffer_r\[39\]* $name]} {
      lassign [$inst getLocation] x y
      puts "QUEUE39 $name $x $y"
    }
  }
  odb::delete_db $db
}
exit
