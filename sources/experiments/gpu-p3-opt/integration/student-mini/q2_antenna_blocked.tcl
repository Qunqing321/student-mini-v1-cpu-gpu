# q2 fallback: default antenna repair (diodes + jumpers) on a clean
# detailed-routed database, with temporary block-level met1/met2 obstructions
# over every macro bbox so the incremental jumper routing cannot cross a macro
# (the macro master OBS alone was not honored by repair_antennas).  The
# obstructions are destroyed before detailed_route, so only legal jumper guides
# remain.
read_db $env(STUDENT_MINI_ODB)
set max_layer $env(STUDENT_MINI_MAX_LAYER)
set_routing_layers -signal met1-$max_layer -clock met3-$max_layer
set block [ord::get_db_block]
set tech [[ord::get_db] getTech]
set obs {}
foreach inst [$block getInsts] {
  set m [$inst getMaster]
  if {![$m isBlock]} { continue }
  set b [$inst getBBox]
  foreach lname {met1 met2} {
    set layer [$tech findLayer $lname]
    if {$layer eq "NULL"} { continue }
    lappend obs [odb::dbObstruction_create $block $layer [$b xMin] [$b yMin] [$b xMax] [$b yMax]]
  }
}
puts "STUDENT_MINI_BLOCKED_OBS [llength $obs]"
set before [check_antennas]
puts "STUDENT_MINI_BLOCKED_BEFORE $before"
repair_antennas -allow_congestion
set mid [check_antennas]
puts "STUDENT_MINI_BLOCKED_MID $mid"
foreach o $obs { odb::delete_dbObstruction $o }
puts "STUDENT_MINI_BLOCKED_OBS_REMOVED"
detailed_route -output_drc $env(STUDENT_MINI_DRC) -droute_end_iter 12 -verbose 1
set after [check_antennas -report_file $env(STUDENT_MINI_ANT)]
puts "STUDENT_MINI_BLOCKED_AFTER $after"
write_db $env(STUDENT_MINI_OUT)
puts "STUDENT_MINI_BLOCKED_COMPLETE"
exit
