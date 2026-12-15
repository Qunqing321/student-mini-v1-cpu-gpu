set db [odb::dbDatabase_create]
set tech [$db getTech]
set tlef "/home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/lef/sky130_fd_sc_hd_tech.lef"
if {![file exists $tlef]} {
  puts "missing $tlef"
  foreach f [glob /home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/lef/*.lef] { puts $f }
  exit
}
odb::read_lef $db $tlef
puts "TECH LAYERS [[$db getTech] getLayers]"
odb::read_lef $db /mnt/d/student-mini-v1-gpu-resign/work/macros/outward/vortex_dp_80x64_w4.lef
set lib [lindex [$db getLibs] 0]
foreach l [$db getLibs] { if {[string match *vortex_dp* [$l getName]]} { set lib $l } }
set m [$lib findMaster vortex_dp_80x64_w4]
set obs [$m getObstructions]
puts "OBS count [llength $obs]"
foreach o $obs {
  if {[catch {set lname [[$o getTechLayer] getName]} err]} {
    puts "layer err $err"
  } else {
    puts "OBS $lname [$o xMin] [$o yMin] [$o xMax] [$o yMax]"
  }
}
exit
