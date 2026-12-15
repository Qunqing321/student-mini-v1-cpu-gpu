# Met4-only q0 clock-root ECO.  Clear all stale guides, load a met4 copy of
# the original net50126 guide, and route that one net on met4.
read_db $env(STUDENT_MINI_ODB)
set block [ord::get_db_block]
set net [$block findNet net50126]
if {$net eq "NULL"} { error "net50126 not found" }
if {[$net isDoNotTouch]} { $net setDoNotTouch 0 }
$net setSigType SIGNAL
set w [$net getWire]
if {$w ne "NULL"} { odb::dbWire_destroy $w }
foreach n [$block getNets] { $n clearGuides }
puts "STUDENT_MINI_Q0_CLEARED_GUIDES"
read_guides $env(STUDENT_MINI_GUIDE)
puts "STUDENT_MINI_Q0_GUIDES_NOW [llength [$net getGuides]]"
set_routing_layers -signal li1-met4
set_nets_to_route {net50126}
detailed_route -output_drc $env(STUDENT_MINI_DRC) -droute_end_iter 4 -no_pin_access -verbose 1
set ant [check_antennas -report_file $env(STUDENT_MINI_ANT)]
puts "STUDENT_MINI_Q0_CLOCK_ROOT_ANTENNA $ant"
$net setSigType CLOCK
write_db $env(STUDENT_MINI_OUT)
puts "STUDENT_MINI_Q0_CLOCK_ROOT_M4_COMPLETE"
