set R /mnt/d/student-mini-v1-gpu-resign
read_liberty /home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty $R/work/macros/out/vortex_sp_64x128_w8/vortex_sp_64x128_w8_TT_1p8V_25C.lib
read_verilog $R/work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-3b5e548feab6024f/6_final.ant.v
link_design vortex_physical_top_q1
read_sdc $R/work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-3b5e548feab6024f/6_final.sdc
read_spef $R/work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-3b5e548feab6024f/6_final.spef
set macro_inst {core.g_clusters[0].cluster.g_sockets[0].socket.dcache.g_cache_wrap[0].cache_wrap.g_cache.cache.g_banks[1].bank.cache_data.g_data_slice[5].data_store.g_asic.sp_ram_asic.genblk1.genblk1.genblk1.g_vortex_sp_64x128_w8.u_macro}
set m_pin [get_pins "${macro_inst}/dout1[27]"]
set load [get_pins {wire39627/A}]
set netname [get_full_name $m_pin]
set netobj [get_nets -of_objects $m_pin]
set net_full [get_full_name $netobj]
set out [open $R/work/optimization/q1_delay_probe.rpt w]
puts $out "PROBE m_pin=[get_full_name $m_pin] net_obj=[get_name $netobj] net_full=$net_full load=[get_full_name $load]"
close $out
catch {report_net $net_full > $R/work/optimization/q1_net_probe.rpt} msg
if {[info exists msg]} {puts "report_net: $msg"}
catch {report_dcalc -from $m_pin -to $load > $R/work/optimization/q1_dcalc.rpt} msg2
if {[info exists msg2]} {puts "report_dcalc: $msg2"}
set endpin {core.g_clusters[0].cluster.g_sockets[0].socket.dcache.g_cache_wrap[0].cache_wrap.g_cache.cache.g_banks[1].bank.core_rsp_queue.genblk1.genblk1.g_eb2.stream_buffer.g_buffer.data_out_r[28]$_DFFE_PP_/D}
catch {report_checks -to [get_pins $endpin] -path_delay max -format full_clock_expanded -digits 4 -fields {slew cap fanout} > $R/work/optimization/q1_endpoint_fields.rpt} msg3
if {[info exists msg3]} {puts "endpoint: $msg3"}
catch {report_check_types -max_slew -max_capacitance -max_fanout > $R/work/optimization/q1_check_types.rpt} msg4
if {[info exists msg4]} {puts "check_types: $msg4"}
foreach pin [list $m_pin $load [get_pins {wire39627/X}] [get_pins {wire39626/A}] [get_pins {wire39626/X}]] {
    puts "ARRIVAL_PIN [get_full_name $pin]"
    catch {report_arrival -digits 6 [get_full_name $pin]} em
    if {[info exists em]} {puts "arrival_err=$em"; unset em}
}
catch {report_net $net_full -digits 6} mnet
if {[info exists mnet]} {puts "net_err=$mnet"}
catch {report_dcalc -from [get_pins {wire39627/A}] -to [get_pins {wire39627/X}] -digits 6 > $R/work/optimization/q1_dcalc_cell.rpt} m5
if {[info exists m5]} {puts "dcalc_cell: $m5"}
exit
