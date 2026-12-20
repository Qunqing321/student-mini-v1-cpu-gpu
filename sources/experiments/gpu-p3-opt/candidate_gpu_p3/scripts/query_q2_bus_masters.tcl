read_db $env(STUDENT_MINI_ODB)
set db [ord::get_db]
set block [ord::get_db_block]
foreach n {place31143 _403042_ _292097_ _292098_ _292105_ place29612 wire40948} {
  set i [$block findInst $n]
  if {$i eq "NULL"} { puts "MISSING $n" } else {
    puts "$n current=[[$i getMaster] getName]"
  }
}
foreach m {mux4_4 mux4_2 mux2i_2 mux2i_1 o221ai_2 o221ai_4 o21ai_2 o21ai_1 buf_8 buf_4 buf_16} {
  set x [$db findMaster sky130_fd_sc_hd__$m]
  if {$x eq "NULL"} { puts "master $m MISSING" } else { puts "master $m OK" }
}
