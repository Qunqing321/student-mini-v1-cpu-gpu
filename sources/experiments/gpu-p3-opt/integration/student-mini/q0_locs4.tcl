set path $env(STUDENT_MINI_ODB)
set db [odb::dbDatabase_create]
odb::read_db $db $path
set block [[$db getChip] getBlock]
set n 0
foreach inst [$block getInsts] {
  set name [$inst getName]
  if {[string first "core_rsp_queue" $name] >= 0} {
    incr n
    if {$n <= 12} {
      lassign [$inst getLocation] x y
      puts "Q $n $name $x $y"
    }
  }
}
puts "total queue insts $n"
exit
