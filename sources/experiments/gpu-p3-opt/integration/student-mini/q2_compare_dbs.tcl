foreach f {5_2_route.oldoutward.odb 5_2_route.anta1.odb 5_2_route.anta1-split.odb 5_2_route.anta1-near.odb 5_2_route.fix.odb} {
  set db [odb::dbDatabase_create]
  set path /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/$f
  if {![file exists $path]} { puts "$f MISSING"; continue }
  odb::read_db $db $path
  set block [[$db getChip] getBlock]
  set net [$block findNet net17509]
  set nd 0
  set nw 0
  foreach it [$net getITerms] {
    if {[string match ANTENNA_* [[$it getInst] getName]]} { incr nd }
  }
  set wire [$net getWire]
  if {$wire ne "NULL"} { set nw 1 }
  puts "$f diodes=$nd iterms=[llength [$net getITerms]] wire=$nw"
  odb::delete_db $db
}
exit
