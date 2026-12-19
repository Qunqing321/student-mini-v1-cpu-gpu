read_db $env(STUDENT_MINI_ODB)
set block [ord::get_db_block]
foreach n {wire54928 wire54927 wire54926 wire49673 wire49672 wire49671 wire49670 place41028 place39909 place38280 place37616} {
  set i [$block findInst $n]
  if {$i eq "NULL"} { puts "MISSING $n" } else {
    lassign [$i getLocation] x y
    puts "$n [[$i getMaster] getName] $x $y"
  }
}
