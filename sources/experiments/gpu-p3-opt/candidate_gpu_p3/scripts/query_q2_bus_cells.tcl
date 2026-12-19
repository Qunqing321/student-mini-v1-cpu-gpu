read_db $env(STUDENT_MINI_ODB)
set block [ord::get_db_block]
foreach n {wire41196 wire39732 wire39731 wire39730 wire39729 _403042_ _292097_} {
  set i [$block findInst $n]
  if {$i eq "NULL"} { puts "MISSING $n" } else {
    lassign [$i getLocation] x y
    puts "$n [[$i getMaster] getName] $x $y"
  }
}
