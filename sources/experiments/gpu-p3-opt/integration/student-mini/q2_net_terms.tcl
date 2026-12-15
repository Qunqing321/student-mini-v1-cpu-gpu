set db [odb::dbDatabase_create]
odb::read_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.oldoutward.odb
set block [[$db getChip] getBlock]
set net [$block findNet net17509]
puts "NET [$net getName] special [$net isSpecial] sigtype [$net getSigType] wiretype [$net getWireType]"
foreach it [$net getITerms] {
  puts "  ITERM inst=[[$it getInst] getName] pin=[[$it getMTerm] getName]"
}
foreach bt [$net getBTerms] {
  puts "  BTERM [$bt getName]"
}
set sw [$net getSWires]
puts "SWIRES [llength $sw]"
foreach s $sw {
  puts "  swire [$s getWireType] special [$s isSpecial]"
}
exit
