# Direct queue-flop pull: move every dcache core_rsp_queue capture flop to the
# driver of its D net (the read-data mux tree next to the SRAM array), without
# moving the shared mux gates.  The previous hook walked only single-fanout
# chains and moved 23 of 152 flops; the critical buffer_r[39] stayed 2.5 mm
# away.  Here the flop itself is pulled to the mux output; detailed placement
# legalizes the cluster.  The queue outputs have ~8 ns slack, the D input is
# the failing half-cycle path.
read_db $env(STUDENT_MINI_ODB)
set block [ord::get_db_block]
set pattern $env(STUDENT_MINI_PULL_PATTERN)
set moved 0; set total 0
foreach inst [$block getInsts] {
  set name [string map [list "\\" ""] [$inst getName]]
  if {![string match $pattern $name]} { continue }
  incr total
  set dterm [$inst findITerm D]
  if {$dterm eq "NULL"} { continue }
  set net [$dterm getNet]
  if {$net eq "NULL"} { continue }
  set drv "NULL"
  foreach it [$net getITerms] {
    if {[$it isOutputSignal]} { set drv [$it getInst]; break }
  }
  if {$drv eq "NULL"} { continue }
  set b [$drv getBBox]
  set cx [expr {([$b xMin] + [$b xMax]) / 2}]
  set cy [expr {([$b yMin] + [$b yMax]) / 2}]
  if {[[$inst getMaster] isBlock] || [$inst getPlacementStatus] in {FIRM LOCKED}} { continue }
  $inst setLocation $cx $cy
  $inst setPlacementStatus PLACED
  incr moved
}
puts "STUDENT_MINI_DIRECT_PULL flops=$total moved=$moved"
detailed_placement
check_placement
puts "STUDENT_MINI_DIRECT_PULL_LEGALIZED"
write_db $env(STUDENT_MINI_OUT)
puts "STUDENT_MINI_DIRECT_PULL_COMPLETE"
exit
