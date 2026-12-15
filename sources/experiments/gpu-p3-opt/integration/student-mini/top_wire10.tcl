set db [odb::dbDatabase_create]
odb::read_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-a09d73aadc72ed95/3_4_place_resized.odb
set block [[$db getChip] getBlock]
puts "CORE [$block getCoreArea]"
set inst [$block findInst wire10]
if {$inst eq "NULL"} { puts "wire10 NULL"; exit }
puts "wire10 loc=[$inst getLocation] orient=[$inst getOrient] status=[$inst getPlacementStatus] master=[[$inst getMaster] getName]"
set b [$inst getBBox]
puts "bbox [$b xMin] [$b yMin] [$b xMax] [$b yMax]"
set mbb [[$inst getMaster] getBBox]
puts "master bbox [$mbb xMin] [$mbb yMin] [$mbb xMax] [$mbb yMax]"
# nearest rows
set r 0
foreach row [$block getRows] {
  set rb [$row getBBox]
  if {[$rb xMin] < [$b xMin] + 100000 && [$rb xMax] > [$b xMin] - 100000 && [$rb yMin] < [$b yMin] + 100000 && [$rb yMax] > [$b yMin] - 100000} {
    incr r
    if {$r <= 6} { puts "ROW [$row getName] [$rb xMin] [$rb yMin] [$rb xMax] [$rb yMax] site=[$row getSite] orient=[$row getOrient]" }
  }
}
puts "near rows $r"
exit
