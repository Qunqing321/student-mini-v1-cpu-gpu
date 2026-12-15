# Fresh detailed route with antenna repair on the global-route database.
# Unlike a re-route of an already detailed database, this gives the router a
# clean pin-access view; the diode/jumper insertion happens before any
# detailed wires exist.
read_db $env(STUDENT_MINI_ODB)
if {![grt::have_routes]} { error "no global routing guides" }
set max_layer $env(STUDENT_MINI_MAX_LAYER)
set_routing_layers -signal met1-$max_layer -clock met3-$max_layer
repair_antennas -allow_congestion
detailed_route -output_drc $env(STUDENT_MINI_DRC) -output_maze $env(STUDENT_MINI_MAZE) \
  -drc_report_iter_step 5 -verbose 1
set ant [check_antennas -report_file $env(STUDENT_MINI_ANT)]
puts "STUDENT_MINI_DRT_ANTENNA_NETS $ant"
write_db $env(STUDENT_MINI_OUT)
puts "STUDENT_MINI_DRT_COMPLETE"
