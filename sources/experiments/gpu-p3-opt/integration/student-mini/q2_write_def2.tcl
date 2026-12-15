set db [odb::dbDatabase_create]
puts "db $db"
puts "write_def command: [info commands write_def]"
odb::read_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.oldoutward.odb
set block [[$db getChip] getBlock]
puts "block [$block getName]"
if {[catch {write_def /mnt/d/student-mini-v1-gpu-resign/work/runs/q2-recovery/test.def} err]} {
  puts "write_def ERR $err"
} else {
  puts "write_def ok"
}
after 1000
if {[file exists /mnt/d/student-mini-v1-gpu-resign/work/runs/q2-recovery/test.def]} {
  puts "file exists [file size /mnt/d/student-mini-v1-gpu-resign/work/runs/q2-recovery/test.def]"
} else {
  puts "file missing"
}
exit
