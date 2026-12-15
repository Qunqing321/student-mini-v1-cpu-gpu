# q2 smaller clock-skew ECO with a guided met4 route for the remaining
# delaybuf_6 X -> clkbuf_0 A net.  Remove delaybuf_7..8 only.
read_db $env(STUDENT_MINI_ODB)
set block [ord::get_db_block]
set net [$block findNet delaynet_6_core_clock]
if {$net eq "NULL"} { error "delaynet_6_core_clock not found" }
set load [[$block findInst clkbuf_0_clk_i] findITerm A]
if {$load eq "NULL"} { error "clkbuf_0_clk_i/A not found" }
$load disconnect
$load connect $net
foreach k {7 8} {
  set inst [$block findInst delaybuf_${k}_core_clock]
  if {$inst eq "NULL"} { puts "STUDENT_MINI_Q2_SKEW4_MISSING $k"; continue }
  delete_instance delaybuf_${k}_core_clock
  catch {delete_net delaynet_${k}_core_clock}
  puts "STUDENT_MINI_Q2_SKEW4_REMOVED $k"
}
set w [$net getWire]
if {$w ne "NULL"} { odb::dbWire_destroy $w }
foreach n [$block getNets] { $n clearGuides }
read_guides $env(STUDENT_MINI_GUIDE)
puts "STUDENT_MINI_Q2_SKEW4_GUIDES [llength [$net getGuides]]"
set_routing_layers -signal li1-met4
set_nets_to_route {delaynet_6_core_clock}
detailed_route -output_drc $env(STUDENT_MINI_DRC) -droute_end_iter 8 -no_pin_access -verbose 1
set ant [check_antennas -report_file $env(STUDENT_MINI_ANT)]
puts "STUDENT_MINI_Q2_SKEW4_ANTENNA $ant"
write_db $env(STUDENT_MINI_OUT)
puts "STUDENT_MINI_Q2_SKEW4_COMPLETE"
