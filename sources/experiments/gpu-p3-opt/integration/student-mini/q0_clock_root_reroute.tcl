# Re-route only the q0 clock root net (wire50309 X -> delaybuf_0 /
# clkbuf_regs_0) on met3/met4.  This one ~1 mm net carries the whole q0 clock
# tree and is the source of the 1.16 ns rise/fall asymmetry seen at full chip.
read_db $env(STUDENT_MINI_ODB)
set block [ord::get_db_block]
set net [$block findNet net50126]
if {$net eq "NULL"} { error "net50126 not found" }
if {[$net isDoNotTouch]} { $net setDoNotTouch 0 }
set w [$net getWire]
if {$w ne "NULL"} { odb::dbWire_destroy $w }
set_routing_layers -signal met1-met4 -clock met3-met4
set_nets_to_route {net50126}
global_route -start_incremental -allow_congestion
global_route -end_incremental -allow_congestion
set_routing_layers -signal met1-met4 -clock met1-met4
detailed_route -output_drc $env(STUDENT_MINI_DRC) -droute_end_iter 8 -no_pin_access -verbose 1
set ant [check_antennas -report_file $env(STUDENT_MINI_ANT)]
puts "STUDENT_MINI_Q0_CLOCK_ROOT_ANTENNA $ant"
write_db $env(STUDENT_MINI_OUT)
puts "STUDENT_MINI_Q0_CLOCK_ROOT_REROUTE_COMPLETE"
