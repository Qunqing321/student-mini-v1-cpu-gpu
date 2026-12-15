set db [odb::dbDatabase_create]
odb::read_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.oldoutward.odb
set block [[$db getChip] getBlock]
set net [$block findNet net17509]
puts "NET bbox [$net getTermBBox]"
set out /mnt/d/student-mini-v1-gpu-resign/work/runs/q2-recovery/q2-old.def
write_def $out
puts "DEF WRITTEN $out"
exit
