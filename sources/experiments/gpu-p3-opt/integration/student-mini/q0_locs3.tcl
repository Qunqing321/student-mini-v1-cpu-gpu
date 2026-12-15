set path $env(STUDENT_MINI_ODB)
set db [odb::dbDatabase_create]
odb::read_db $db $path
set block [[$db getChip] getBlock]
set n 0
foreach inst [$block getInsts] {
  set name [$inst getName]
  if {[string match *g_data_slice*_vortex_sp_64x128_w8.u_macro $name]} {
    set idx ""
    if {[regexp {g_data_slice.([0-9]+).} $name -> idx]} {}
    lassign [$inst getLocation] x y
    puts "MACRO $idx $x $y"
  }
  if {[string match *core_rsp_queue*buffer_r.39.* $name]} {
    lassign [$inst getLocation] x y
    puts "QUEUE39 $x $y"
    incr n
  }
}
puts "queue matches $n"
exit
