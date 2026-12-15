set db [odb::dbDatabase_create]
odb::read_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.odb
set chip [$db getChip]
set block [$chip getBlock]
set net [$block findNet net17509]
puts "NET [$net getName]"
puts "ITERMS"
foreach it [$net getITerms] {
  set inst [$it getInst]
  set mterm [$it getMTerm]
  puts "  [$inst getName] [$mterm getName]"
}
puts "BTERMS"
foreach bt [$net getBTerms] { puts "  [$bt getName]" }
exit
