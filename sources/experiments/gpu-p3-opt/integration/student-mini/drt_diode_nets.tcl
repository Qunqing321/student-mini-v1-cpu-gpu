# Route only the nets that carry antenna diodes.  Used when a full
# detailed-route pass over the repaired database exceeds the memory budget.
read_db $env(STUDENT_MINI_ODB)
set block [ord::get_db_block]
set nets {}
foreach net [$block getNets] {
  foreach it [$net getITerms] {
    set inst [$it getInst]
    if {$inst ne "NULL" && [string match "ANTENNA_*" [$inst getName]]} {
      lappend nets [$net getName]
      break
    }
  }
}
set nets [lsort -unique $nets]
puts "STUDENT_MINI_DIODE_NETS [llength $nets]"
if {[llength $nets] == 0} { error "no diode nets found" }
set_nets_to_route $nets
set max_layer $env(STUDENT_MINI_MAX_LAYER)
set_routing_layers -signal met1-$max_layer
detailed_route -output_drc $env(STUDENT_MINI_DRC) -droute_end_iter 64 -verbose 1
set after [check_antennas -report_file $env(STUDENT_MINI_ANT)]
puts "STUDENT_MINI_ANTENNA_AFTER $after"
write_db $env(STUDENT_MINI_OUT)
puts "STUDENT_MINI_DIODE_DRT_COMPLETE"
