# q2: after removing the 30 antenna diodes and net17509's bad wire/guides,
# route the net incrementally (strict, no -allow_congestion) and then run
# detailed routing.  If the guides avoid the dp macro, the net should route
# cleanly and the antenna check tells us whether a diode-only repair is needed.
read_db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.nodiodes.odb
set_routing_layers -signal met1-met4 -clock met3-met4
set net [[ord::get_db_block] findNet net17509]
puts "NET17509 iterms=[llength [$net getITerms]] wire=[$net getWire] guides=[llength [$net getGuides]]"
global_route -start_incremental
global_route -end_incremental
puts "NET17509 after grt guides=[llength [$net getGuides]]"
detailed_route \
  -output_drc /mnt/d/student-mini-v1-gpu-resign/work/orfs/reports/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_route_drc.nodiodes2.rpt \
  -droute_end_iter 5 -verbose 1
set ant [check_antennas -report_file /mnt/d/student-mini-v1-gpu-resign/work/orfs/reports/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/drt_antennas.nodiodes2.log]
puts "STUDENT_MINI_NODIODES2_ANTENNA $ant"
write_db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.nodiodes2.odb
puts "STUDENT_MINI_NODIODES2_COMPLETE"
exit
