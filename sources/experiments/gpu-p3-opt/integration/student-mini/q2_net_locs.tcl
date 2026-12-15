set db [odb::dbDatabase_create]
odb::read_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.oldoutward.odb
set block [[$db getChip] getBlock]
set net [$block findNet net17509]
set nmac 0
set nant 0
foreach it [$net getITerms] {
  set inst [$it getInst]
  set name [$inst getName]
  set loc [$inst getLocation]
  if {[string match ANTENNA_* $name]} {
    incr nant
  } else {
    puts "SIG $name pin=[[$it getMTerm] getName] loc=$loc bbox=[$inst getBBox]"
    incr nmac
  }
}
puts "antenna diodes $nant"
# print first few antenna locations
set k 0
foreach it [$net getITerms] {
  set inst [$it getInst]
  if {[string match ANTENNA_* [$inst getName]]} {
    incr k
    if {$k <= 8} { puts "ANT [$inst getName] loc [$inst getLocation]" }
  }
}
exit
