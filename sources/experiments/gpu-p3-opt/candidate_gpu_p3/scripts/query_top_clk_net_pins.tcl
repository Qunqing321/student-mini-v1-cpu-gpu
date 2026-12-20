read_db $env(STUDENT_MINI_ODB)
set block [ord::get_db_block]
set net [$block findNet clknet_1_1_2_clk_i]
foreach it [$net getITerms] {
  set b [$it getBBox]
  puts "ITERM [$it getInst] [$it getMTerm] bbox [$b xMin] [$b yMin] [$b xMax] [$b yMax]"
}
