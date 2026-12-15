# Re-route the q0 dcache-read critical bus on met3/met4.  The path from the
# sp_ram_64x128 dout1 pin to core_rsp_queue runs over a ~2.5 mm met1/met2
# repeater chain; the upper metals are far less resistive and free in the
# 20%-utilized block.  No cells or logic change.
read_db $env(STUDENT_MINI_ODB)
set block [ord::get_db_block]
set names {
  core.g_clusters[0].cluster.g_sockets[0].socket.dcache.g_cache_wrap[0].cache_wrap.g_cache.cache.g_banks[0].bank.cache_data.g_data_slice[6].data_store.g_asic.sp_ram_asic.macro_rdata[38]
  net54746 net54745 net54744 net49490 net49489 net49488 net49487
  _109192_ _038022_ net40845
  core.g_clusters[0].cluster.g_sockets[0].socket.dcache.g_cache_wrap[0].cache_wrap.g_cache.cache.g_banks[0].bank.cache_data.g_data_slice[6].data_store.g_asic.sp_ram_asic.rdata[38]
  net39726 _174987_ _174990_ net38097
  core.g_clusters[0].cluster.g_sockets[0].socket.dcache.g_cache_wrap[0].cache_wrap.g_cache.cache.g_banks[0].bank.core_rsp_queue.data_in[39]
  net37433
}
set actual {}
foreach n $names {
  set net [$block findNet $n]
  if {$net eq "NULL"} { puts "STUDENT_MINI_Q0_BUS_NET_MISSING $n"; continue }
  if {[$net isDoNotTouch]} { $net setDoNotTouch 0 }
  set w [$net getWire]
  if {$w ne "NULL"} { odb::dbWire_destroy $w }
  lappend actual $n
}
puts "STUDENT_MINI_Q0_BUS_NETS [llength $actual]"
if {[llength $actual] == 0} { error "no critical bus nets found" }
set_routing_layers -signal met3-met4 -clock met3-met4
set_nets_to_route $actual
global_route -start_incremental -allow_congestion
global_route -end_incremental -allow_congestion
# DRT validates the guides of every net against the global range; restore the
# full range so existing met1/met2 guides of the untouched nets are legal, and
# let the selected nets follow their new met3/met4 guides.
set_routing_layers -signal met1-met4 -clock met1-met4
detailed_route -output_drc $env(STUDENT_MINI_DRC) -droute_end_iter 16 -no_pin_access -verbose 1
set ant [check_antennas -report_file $env(STUDENT_MINI_ANT)]
puts "STUDENT_MINI_Q0_BUS_ANTENNA $ant"
write_db $env(STUDENT_MINI_OUT)
puts "STUDENT_MINI_Q0_BUS_REROUTE_COMPLETE"
