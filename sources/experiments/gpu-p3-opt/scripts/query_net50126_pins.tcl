read_db $env(STUDENT_MINI_ODB)
set block [ord::get_db_block]
set net [$block findNet net50126]
foreach it [$net getITerms] {
  set b [$it getBBox]
  puts "ITERM [$it getInst] [$it getMTerm] [expr {([$b xMin]+[$b xMax])/2}] [expr {([$b yMin]+[$b yMax])/2}] bbox [$b xMin] [$b yMin] [$b xMax] [$b yMax]"
}
