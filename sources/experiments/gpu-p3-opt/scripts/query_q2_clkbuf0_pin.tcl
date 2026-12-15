read_db $env(STUDENT_MINI_ODB)
set block [ord::get_db_block]
set i [$block findInst clkbuf_0_clk_i]
set it [$i findITerm A]
set b [$it getBBox]
puts "CLKBUF0_A bbox [$b xMin] [$b yMin] [$b xMax] [$b yMax]"
set j [$block findInst delaybuf_6_core_clock]
set jt [$j findITerm X]
set b2 [$jt getBBox]
puts "DELAYBUF6_X bbox [$b2 xMin] [$b2 yMin] [$b2 xMax] [$b2 yMax]"
