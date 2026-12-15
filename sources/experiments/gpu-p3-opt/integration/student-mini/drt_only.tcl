# Detailed route a database that already has antenna diodes/guides, in a fresh
# process (used when repair_antennas + detailed_route in one process exceeds
# the memory budget).
read_db $env(STUDENT_MINI_ODB)
set max_layer $env(STUDENT_MINI_MAX_LAYER)
set_routing_layers -signal met1-$max_layer
detailed_route -output_drc $env(STUDENT_MINI_DRC) -droute_end_iter 64 -verbose 1
set after [check_antennas -report_file $env(STUDENT_MINI_ANT)]
puts "STUDENT_MINI_ANTENNA_AFTER $after"
write_db $env(STUDENT_MINI_OUT)
puts "STUDENT_MINI_ANTENNA_DRT_COMPLETE"
