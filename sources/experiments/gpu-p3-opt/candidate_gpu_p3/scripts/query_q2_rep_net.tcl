read_db $env(STUDENT_MINI_ODB)
set block [ord::get_db_block]
foreach n {place31143 wire40948} {
  set i [$block findInst $n]
  puts "INST $n [[$i getMaster] getName]"
  foreach it [$i getITerms] {
    set net [$it getNet]
    if {$net eq "NULL"} { set nn NULL } else { set nn [$net getName] }
    puts "  [$it getMTerm] $nn"
  }
}
set net [[[$block findInst place31143] findITerm X] getNet]
set b [$net getTermBBox]
puts "NET [$net getName] bbox [$b xMin] [$b yMin] [$b xMax] [$b yMax]"
