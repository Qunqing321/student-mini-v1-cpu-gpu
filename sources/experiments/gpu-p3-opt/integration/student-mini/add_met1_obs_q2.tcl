set db [odb::dbDatabase_create]
odb::read_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.odb
set chip [$db getChip]
set block [$chip getBlock]
set tech [$db getTech]
set layer [$tech findLayer met1]
set obs [odb::dbObstruction_create $block $layer 2234210 1997720 2848050 2276460]
puts "STUDENT_MINI_OBS_CREATED"
odb::write_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.met1obs.odb
puts "STUDENT_MINI_OBS_WRITTEN"
exit
