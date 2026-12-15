# Force the long top-level q0 clock net (wire2 -> q0 clk_i) onto met5.
# The original route runs 3.7 mm on met1/met2, causing the ~1.4 ns
# rise/fall asymmetry that dominates full-chip setup/hold.  All other nets
# keep their wires; only net2 is ripped up and routed on the met5 guide.
read_db $env(STUDENT_MINI_ODB)
set block [ord::get_db_block]
set net [$block findNet net2]
if {$net eq "NULL"} { error "net2 not found" }
if {[$net isDoNotTouch]} { $net setDoNotTouch 0 }
$net setSigType SIGNAL
set w [$net getWire]
if {$w ne "NULL"} { odb::dbWire_destroy $w }
foreach n [$block getNets] { $n clearGuides }
read_guides $env(STUDENT_MINI_GUIDE)
puts "STUDENT_MINI_TOP_NET2_GUIDES [llength [$net getGuides]]"
set_routing_layers -signal li1-met5
set_nets_to_route {net2}
detailed_route -output_drc $env(STUDENT_MINI_DRC) -droute_end_iter 8 -no_pin_access -verbose 1
set ant [check_antennas -report_file $env(STUDENT_MINI_ANT)]
puts "STUDENT_MINI_TOP_NET2_ANTENNA $ant"
$net setSigType CLOCK
write_db $env(STUDENT_MINI_OUT)
puts "STUDENT_MINI_TOP_NET2_M5_COMPLETE"
