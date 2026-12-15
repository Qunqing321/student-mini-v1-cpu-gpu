# Re-route only the top-level clock nets on the upper metals.  The original
# top route sent the 3.7 mm q0 clock branch over met1/met2 (about 3 ns and a
# huge rise/fall asymmetry); met4/met5 are free over the blocks (met5 OBS
# removed in the top views), so the same topology on the upper layers removes
# most of that wire delay without changing the clock tree cells.
read_db $env(STUDENT_MINI_ODB)
set_routing_layers -signal met1-met5 -clock met4-met5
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
puts "STUDENT_MINI_TOP_CLOCK_NETS $n"
if {$n == 0} { error "no clock nets found" }
global_route -start_incremental -allow_congestion
global_route -end_incremental -allow_congestion
detailed_route -output_drc $env(STUDENT_MINI_DRC) -droute_end_iter 64 -verbose 1
set ant [check_antennas -report_file $env(STUDENT_MINI_ANT)]
puts "STUDENT_MINI_TOP_CLOCK_ANTENNA $ant"
write_db $env(STUDENT_MINI_OUT)
puts "STUDENT_MINI_TOP_CLOCK_REROUTE_COMPLETE"
