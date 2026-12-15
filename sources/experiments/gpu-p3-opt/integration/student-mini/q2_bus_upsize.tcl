# q2 data-bus ECO: upsize the weak repeaters on the icache macro->queue path.
read_db $env(STUDENT_MINI_ODB)
remove_fillers
set db [ord::get_db]
set block [ord::get_db_block]
set swaps {
  wire41196 sky130_fd_sc_hd__clkbuf_4
  wire39732 sky130_fd_sc_hd__buf_4
  wire39731 sky130_fd_sc_hd__buf_4
  wire39730 sky130_fd_sc_hd__buf_8
  wire39729 sky130_fd_sc_hd__buf_8
  place31143 sky130_fd_sc_hd__buf_8
  _403042_ sky130_fd_sc_hd__mux2i_2
  _292098_ sky130_fd_sc_hd__o21ai_2
  _292105_ sky130_fd_sc_hd__mux4_4
  place29612 sky130_fd_sc_hd__buf_16
}
set changed {}
set nets {}
foreach {name master} $swaps {
  set i [$block findInst $name]
  if {$i eq "NULL"} { puts "STUDENT_MINI_Q2_BUS_MISSING $name"; continue }
  set m [$db findMaster $master]
  if {$m eq "NULL"} { puts "STUDENT_MINI_Q2_BUS_NOMASTER $master"; continue }
  foreach it [$i getITerms] {
    set n [$it getNet]
    if {$n ne "NULL" && ![$n isSpecial]} { lappend nets [$n getName] }
  }
  $i swapMaster $m
  $i setPlacementStatus PLACED
  lappend changed $i
  puts "STUDENT_MINI_Q2_BUS_SWAP $name $master"
}
set nets [lsort -unique $nets]
puts "STUDENT_MINI_Q2_BUS_NETS [llength $nets]"
set fixed {}
foreach i [$block getInsts] {
  if {$i in $changed} { continue }
  set mn [[$i getMaster] getName]
  if {[string match "sky130_fd_sc_hd__fill_*" $mn] || [string match "*decap*" $mn]} { continue }
  if {[$i getPlacementStatus] eq "PLACED"} { $i setPlacementStatus FIRM; lappend fixed $i }
}
detailed_placement
foreach i $fixed { $i setPlacementStatus PLACED }
check_placement
foreach n $nets {
  set net [$block findNet $n]
  if {$net eq "NULL"} { continue }
  set w [$net getWire]
  if {$w ne "NULL"} { odb::dbWire_destroy $w }
}
set_routing_layers -signal met1-met4
set_nets_to_route $nets
detailed_route -output_drc $env(STUDENT_MINI_DRC) -droute_end_iter 16 -verbose 1
set ant [check_antennas -report_file $env(STUDENT_MINI_ANT)]
puts "STUDENT_MINI_Q2_BUS_ANTENNA $ant"
filler_placement "sky130_fd_sc_hd__fill_1 sky130_fd_sc_hd__fill_2 sky130_fd_sc_hd__fill_4 sky130_fd_sc_hd__fill_8"
write_db $env(STUDENT_MINI_OUT)
puts "STUDENT_MINI_Q2_BUS_COMPLETE"
