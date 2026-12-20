read_db $env(STUDENT_MINI_ODB)
set block [ord::get_db_block]
set found 0
foreach i [$block getInsts] {
  set n [$i getName]
  if {[string match "delaybuf_*" $n]} {
    lassign [$i getLocation] x y
    set net ""
    foreach it [$i getITerms] {
      if {[[$it getMTerm] getName] eq "X"} { set net [$it getNet] }
    }
    if {$net eq "NULL"} { set nn NULL } else { set nn [$net getName] }
    puts "$n [[$i getMaster] getName] $x $y outnet $nn"
    incr found
  }
}
puts "DELAYBUF_COUNT $found"
