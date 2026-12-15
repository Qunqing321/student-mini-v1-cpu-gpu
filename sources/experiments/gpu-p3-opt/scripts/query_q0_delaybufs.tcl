read_db $env(STUDENT_MINI_ODB)
set block [ord::get_db_block]
for {set k 0} {$k <= 8} {incr k} {
  set n delaybuf_${k}_core_clock
  set i [$block findInst $n]
  if {$i eq "NULL"} { puts "MISSING $n"; continue }
  lassign [$i getLocation] x y
  set net ""
  foreach it [$i getITerms] {
    if {[[$it getMTerm] getName] eq "X"} { set net [$it getNet] }
  }
  if {$net eq "NULL"} { set nn NULL } else { set nn [$net getName] }
  puts "$n [[$i getMaster] getName] $x $y outnet $nn"
}
