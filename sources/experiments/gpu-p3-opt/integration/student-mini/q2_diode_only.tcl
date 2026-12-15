# q2: after the clean (diode-free) net17509 route, insert antenna diodes only
# (no jumper guides) and route the short diode connections.  The previous
# antenna rounds failed because repair_antennas' incremental global route added
# a met2 jumper through the dp macro; -diode_only never creates that jumper.
read_db $env(STUDENT_MINI_ODB)
set max_layer $env(STUDENT_MINI_MAX_LAYER)
set_routing_layers -signal met1-$max_layer -clock met3-$max_layer
set before [check_antennas]
puts "STUDENT_MINI_DIODE_ONLY_BEFORE $before"
# one iteration: repair_antennas on an already detailed-routed database
repair_antennas -diode_only -allow_congestion
set mid [check_antennas]
puts "STUDENT_MINI_DIODE_ONLY_MID $mid"
detailed_route -output_drc $env(STUDENT_MINI_DRC) -droute_end_iter 12 -verbose 1
set after [check_antennas -report_file $env(STUDENT_MINI_ANT)]
puts "STUDENT_MINI_DIODE_ONLY_AFTER $after"
write_db $env(STUDENT_MINI_OUT)
puts "STUDENT_MINI_DIODE_ONLY_COMPLETE"
exit
