read_db $env(STUDENT_MINI_ODB)
set block [ord::get_db_block]
foreach n {delaynet_6_core_clock} {
  set net [$block findNet $n]
  foreach it [$net getITerms] {
    set b [$it getBBox]
    puts "ITERM [$it getInst] [$it getMTerm] bbox [$b xMin] [$b yMin] [$b xMax] [$b yMax]"
  }
}
set i [$block findInst clkbuf_0_clk_i]
if {$i ne "NULL"} { lassign [$i getLocation] x y; puts "CLKBUF0 $x $y" } else { puts "CLKBUF0 MISSING" }
