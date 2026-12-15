set db [odb::dbDatabase_create]
odb::read_lef $db /mnt/d/student-mini-v1-gpu-resign/work/macros/outward/vortex_dp_80x64_w4.lef
set lib [$db findLib vortex_dp_80x64_w4]
if {$lib eq "NULL"} { set lib [lindex [$db getLibs] 0] }
puts "LIB [$lib getName]"
set m [$lib findMaster vortex_dp_80x64_w4]
puts "MASTER [$m getName]"
set obs [$m getObstructions]
puts "OBS count [llength $obs]"
set o [lindex $obs 0]
puts "first obj: $o type [$o getObjectType]"
puts "methods: [$o getObjectType]"
foreach mm {xMin yMin xMax yMax getTechLayer getLayer} {
  if {[catch {$o $mm} res]} { puts "$mm ERR $res" } else { puts "$mm -> $res" }
}
exit
