# Antenna repair only (no detailed route) so the following detailed-route
# process starts from a clean heap.  The diode stubs and their GRT guides are
# saved in the output database.
read_db $env(STUDENT_MINI_ODB)
foreach net [[ord::get_db_block] getNets] { if {[$net isDoNotTouch]} { $net setDoNotTouch 0 } }
set max_layer $env(STUDENT_MINI_MAX_LAYER)
set_routing_layers -signal met1-$max_layer
set before [check_antennas]
puts "STUDENT_MINI_ANTENNA_BEFORE $before"
if {$before == 0} {
  puts "STUDENT_MINI_ANTENNA_ROUND_SKIPPED"
  exit
}
set mode [expr {[info exists env(STUDENT_MINI_ANTENNA_MODE)] ? $env(STUDENT_MINI_ANTENNA_MODE) : ""}]
switch -- $mode {
  ""       { repair_antennas -allow_congestion }
  "jumper" { repair_antennas -allow_congestion -jumper_only }
  "diode"  { repair_antennas -allow_congestion -diode_only }
  default  { error "unsupported repair-only mode $mode" }
}
puts "STUDENT_MINI_ANTENNA_MODE [expr {$mode eq {} ? {default} : $mode}]"
set mid [check_antennas -report_file $env(STUDENT_MINI_ANT).mid]
puts "STUDENT_MINI_ANTENNA_MID $mid"
write_db $env(STUDENT_MINI_OUT)
puts "STUDENT_MINI_ANTENNA_REPAIR_COMPLETE"
