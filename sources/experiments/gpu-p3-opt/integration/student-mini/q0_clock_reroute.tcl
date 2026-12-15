# Re-route only the q0 clock nets on met3/met4.  The block clock root net is
# about 1 mm long and was routed on met1/met2 with a large rise/fall asymmetry;
# met3/met4 are far less resistive and are free enough in the 20%-utilized
# block.  No cells are added or removed.
read_db $env(STUDENT_MINI_ODB)
set_routing_layers -signal met1-met4 -clock met3-met4
set block [ord::get_db_block]
set n 0
foreach net [$block getNets] {
  set is_clk 0
  if {[catch {$net isClock} v]} { set v 0 }
  if {$v} { set is_clk 1 }
  if {[catch {$net getSigType} t]} { set t "" }
  if {$t eq "CLOCK"} { set is_clk 1 }
  if {$is_clk} {
    set w [$net getWire]
    if {$w ne "NULL"} {
      odb::dbWire_destroy $w
      incr n
    }
  }
}
puts "STUDENT_MINI_Q0_CLOCK_NETS $n"
if {$n == 0} { error "no clock nets found" }
global_route -start_incremental -allow_congestion
global_route -end_incremental -allow_congestion
detailed_route -output_drc $env(STUDENT_MINI_DRC) -droute_end_iter 16 -no_pin_access -verbose 1
set ant [check_antennas -report_file $env(STUDENT_MINI_ANT)]
puts "STUDENT_MINI_Q0_CLOCK_ANTENNA $ant"
write_db $env(STUDENT_MINI_OUT)
puts "STUDENT_MINI_Q0_CLOCK_REROUTE_COMPLETE"
