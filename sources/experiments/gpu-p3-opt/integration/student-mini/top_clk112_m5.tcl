# Force the shared q1/q2/q3 top clock net onto met5.
read_db $env(STUDENT_MINI_ODB)
set block [ord::get_db_block]
set net [$block findNet clknet_1_1_2_clk_i]
if {$net eq "NULL"} { error "clknet_1_1_2_clk_i not found" }
if {[$net isDoNotTouch]} { $net setDoNotTouch 0 }
$net setSigType SIGNAL
set w [$net getWire]
if {$w ne "NULL"} { odb::dbWire_destroy $w }
foreach n [$block getNets] { $n clearGuides }
read_guides $env(STUDENT_MINI_GUIDE)
puts "STUDENT_MINI_TOP_CLK112_GUIDES [llength [$net getGuides]]"
set_routing_layers -signal li1-met5
set_nets_to_route {clknet_1_1_2_clk_i}
detailed_route -output_drc $env(STUDENT_MINI_DRC) -droute_end_iter 8 -no_pin_access -verbose 1
set ant [check_antennas -report_file $env(STUDENT_MINI_ANT)]
puts "STUDENT_MINI_TOP_CLK112_ANTENNA $ant"
$net setSigType CLOCK
write_db $env(STUDENT_MINI_OUT)
puts "STUDENT_MINI_TOP_CLK112_M5_COMPLETE"
