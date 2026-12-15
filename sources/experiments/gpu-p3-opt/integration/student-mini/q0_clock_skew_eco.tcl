# q0 clock-skew ECO: remove delaybuf_4..8 from the SRAM clock branch so the
# SRAM launch clock arrives ~0.75 ns earlier.  The queue capture clock is on a
# separate branch; this trades SRAM-capture hold margin for the critical
# macro-to-queue setup path.  Verify hold afterwards.
read_db $env(STUDENT_MINI_ODB)
set block [ord::get_db_block]
set net [$block findNet delaynet_3_core_clock]
if {$net eq "NULL"} { error "delaynet_3_core_clock not found" }
set load [[$block findInst clkbuf_0_clk_i] findITerm A]
if {$load eq "NULL"} { error "clkbuf_0_clk_i/A not found" }
$load disconnect
$load connect $net
foreach k {4 5 6 7 8} {
  set inst [$block findInst delaybuf_${k}_core_clock]
  if {$inst eq "NULL"} { puts "STUDENT_MINI_Q0_SKEW_MISSING $k"; continue }
  delete_instance delaybuf_${k}_core_clock
  catch {delete_net delaynet_${k}_core_clock}
  puts "STUDENT_MINI_Q0_SKEW_REMOVED $k"
}
set w [$net getWire]
if {$w ne "NULL"} { odb::dbWire_destroy $w }
set_routing_layers -signal met1-met4
set_nets_to_route {delaynet_3_core_clock}
detailed_route -output_drc $env(STUDENT_MINI_DRC) -droute_end_iter 8 -no_pin_access -verbose 1
set ant [check_antennas -report_file $env(STUDENT_MINI_ANT)]
puts "STUDENT_MINI_Q0_SKEW_ANTENNA $ant"
write_db $env(STUDENT_MINI_OUT)
puts "STUDENT_MINI_Q0_SKEW_COMPLETE"
