read_db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.fullobs.odb
set_routing_layers -signal met1-met4 -clock met3-met4
detailed_route \
  -output_drc /mnt/d/student-mini-v1-gpu-resign/work/orfs/reports/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_route_drc.fullobs.rpt \
  -output_maze /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/maze.fullobs.log \
  -droute_end_iter 3 -verbose 1
set ant [check_antennas -report_file /mnt/d/student-mini-v1-gpu-resign/work/orfs/reports/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/drt_antennas.fullobs.log]
puts "STUDENT_MINI_FULLOBS_ANTENNA_NETS $ant"
write_db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.fullobs2.odb
puts "STUDENT_MINI_FULLOBS_COMPLETE"
exit
