# Insert one repeater on the long q2 net31040 between place31143 and
# wire40948.  This is the 1.62 ns net on the remaining critical path.
read_db $env(STUDENT_MINI_ODB)
remove_fillers
set block [ord::get_db_block]
set db [ord::get_db]
set net [$block findNet net31040]
if {$net eq "NULL"} { error "net31040 not found" }
set load [[$block findInst wire40948] findITerm A]
if {$load eq "NULL"} { error "wire40948/A not found" }
set buf [odb::dbInst_create $block [$db findMaster sky130_fd_sc_hd__buf_8] q2_bus_rep]
set nn [odb::dbNet_create $block q2_bus_rep_net]
$load disconnect
$load connect $nn
[$buf findITerm X] connect $nn
[$buf findITerm A] connect $net
foreach pg {VPWR VPB} { set t [$buf findITerm $pg]; if {$t ne "NULL"} { $t connect [$block findNet VDD] } }
foreach pg {VGND VNB} { set t [$buf findITerm $pg]; if {$t ne "NULL"} { $t connect [$block findNet VSS] } }
$buf setLocation 1839500 2159700
$buf setPlacementStatus PLACED
puts "STUDENT_MINI_Q2_REP_INSERTED"
set fixed {}
foreach i [$block getInsts] {
  if {$i eq $buf} { continue }
  if {[$i getPlacementStatus] eq "PLACED"} { $i setPlacementStatus FIRM; lappend fixed $i }
}
detailed_placement
foreach i $fixed { $i setPlacementStatus PLACED }
check_placement
foreach n {net31040 q2_bus_rep_net} {
  set x [$block findNet $n]
  if {$x eq "NULL"} { continue }
  set w [$x getWire]
  if {$w ne "NULL"} { odb::dbWire_destroy $w }
}
set_routing_layers -signal met1-met4
set_nets_to_route {net31040 q2_bus_rep_net}
detailed_route -output_drc $env(STUDENT_MINI_DRC) -droute_end_iter 16 -verbose 1
set ant [check_antennas -report_file $env(STUDENT_MINI_ANT)]
puts "STUDENT_MINI_Q2_REP_ANTENNA $ant"
filler_placement "sky130_fd_sc_hd__fill_1 sky130_fd_sc_hd__fill_2 sky130_fd_sc_hd__fill_4 sky130_fd_sc_hd__fill_8"
write_db $env(STUDENT_MINI_OUT)
puts "STUDENT_MINI_Q2_REP_COMPLETE"
