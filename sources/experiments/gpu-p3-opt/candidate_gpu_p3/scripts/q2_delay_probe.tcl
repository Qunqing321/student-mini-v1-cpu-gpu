set R /mnt/d/student-mini-v1-gpu-resign
set Q2 $R/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-final-9e4cc74b5dbf4d0a
read_liberty /home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
foreach lib [glob $R/work/macros/out/*/*_TT_1p8V_25C.lib] {
  read_liberty $lib
}
read_verilog $Q2/6_final.v
link_design vortex_physical_top_q2
read_sdc $Q2/6_final.sdc
read_spef $Q2/6_final.spef
set drv [get_pins {rebuffer43535/X}]
set macro_inst {core.g_clusters[0].cluster.g_sockets[0].socket.icache.g_cache_wrap[0].cache_wrap.g_cache.cache.g_banks[0].bank.cache_data.g_data_slice[5].data_store.g_asic.sp_ram_asic.g_vortex_sp_32x256_w1.u_macro}
set load [get_pins "${macro_inst}/addr1[6]"]
set netobj [get_nets -of_objects $drv]
set net_full [get_full_name $netobj]
set out [open $R/work/optimization/q2_delay_probe.log w]
puts $out "PROBE driver=[get_full_name $drv] load=[get_full_name $load] net=$net_full"
foreach pin [list $drv $load] {
  puts $out "ARRIVAL_PIN [get_full_name $pin]"
  report_arrival -digits 6 [get_full_name $pin]
}
puts $out "--- report_net ---"
report_net $net_full -digits 6
puts $out "--- report_checks to load with fields ---"
catch {report_checks -to $load -path_delay max -format full_clock_expanded -digits 4 -fields {slew cap fanout} > $R/work/optimization/q2_net_endpoint_fields.rpt} msg
if {[info exists msg]} {puts $out "endpoint: $msg"}
close $out
exit
