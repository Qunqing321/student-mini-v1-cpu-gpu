# Targeted q0 dcache-read bus ECO: upsize the weak repeater cells on the
# critical macro -> core_rsp_queue path, legalize only those cells, and
# re-route only the nets attached to them.  Logic is unchanged.
read_db $env(STUDENT_MINI_ODB)
remove_fillers
set db [ord::get_db]
set block [ord::get_db_block]
set swaps {
  wire54928 sky130_fd_sc_hd__clkbuf_4
  wire54927 sky130_fd_sc_hd__clkbuf_8
  wire54926 sky130_fd_sc_hd__buf_16
  wire49673 sky130_fd_sc_hd__buf_4
  wire49672 sky130_fd_sc_hd__buf_4
  wire49671 sky130_fd_sc_hd__buf_12
  wire49670 sky130_fd_sc_hd__buf_12
  place41028 sky130_fd_sc_hd__buf_16
  place39909 sky130_fd_sc_hd__buf_16
  place38280 sky130_fd_sc_hd__buf_16
  place37616 sky130_fd_sc_hd__buf_16
}
set changed {}
set nets {}
foreach {name master} $swaps {
  set i [$block findInst $name]
  if {$i eq "NULL"} { puts "STUDENT_MINI_Q0_BUS_ECO_MISSING $name"; continue }
  set m [$db findMaster $master]
  if {$m eq "NULL"} { puts "STUDENT_MINI_Q0_BUS_ECO_NOMASTER $master"; continue }
  foreach it [$i getITerms] {
    set n [$it getNet]
    if {$n ne "NULL" && ![$n isSpecial]} { lappend nets [$n getName] }
  }
  $i swapMaster $m
  $i setPlacementStatus PLACED
  lappend changed $i
  puts "STUDENT_MINI_Q0_BUS_ECO_SWAP $name $master"
}
set nets [lsort -unique $nets]
puts "STUDENT_MINI_Q0_BUS_ECO_NETS [llength $nets]"
set fixed {}
foreach i [$block getInsts] {
  if {$i in $changed} { continue }
  if {[$i getPlacementStatus] eq "PLACED"} {
    $i setPlacementStatus FIRM
    lappend fixed $i
  }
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
puts "STUDENT_MINI_Q0_BUS_ECO_ANTENNA $ant"
filler_placement "sky130_fd_sc_hd__fill_1 sky130_fd_sc_hd__fill_2 sky130_fd_sc_hd__fill_4 sky130_fd_sc_hd__fill_8"
write_db $env(STUDENT_MINI_OUT)
puts "STUDENT_MINI_Q0_BUS_ECO_COMPLETE"
