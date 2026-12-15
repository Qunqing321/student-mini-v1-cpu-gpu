read_db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.met1strip.odb
set_routing_layers -signal met1-met4 -clock met3-met4
global_route -allow_congestion -congestion_report_iter_step 5
detailed_route \
  -output_drc /mnt/d/student-mini-v1-gpu-resign/work/orfs/reports/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_route_drc.met1strip.rpt \
  -output_maze /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/maze.met1strip.log \
  -droute_end_iter 3 -verbose 1
set ant [check_antennas -report_file /mnt/d/student-mini-v1-gpu-resign/work/orfs/reports/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/drt_antennas.met1strip.log]
puts "STUDENT_MINI_MET1STRIP_ANTENNA_NETS $ant"
write_db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.met1strip2.odb
puts "STUDENT_MINI_MET1STRIP_COMPLETE"
exit
