set db [odb::dbDatabase_create]
odb::read_lef $db /home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/lef/sky130_fd_sc_hd.tlef
odb::read_lef $db /home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/lef/sky130_fd_sc_hd_merged.lef
odb::read_lef $db /mnt/d/student-mini-v1-gpu-resign/work/macros/outward/vortex_dp_80x64_w4.lef
set lib ""
foreach l [$db getLibs] { if {[string match *vortex_dp* [$l getName]]} { set lib $l } }
puts "LIB [$lib getName]"
set m [$lib findMaster vortex_dp_80x64_w4]
set obs [$m getObstructions]
puts "OBS count [llength $obs]"
set i 0
foreach o $obs {
  incr i
  if {$i > 6} break
  if {[catch {set lname [[$o getTechLayer] getName]} err]} {
    puts "layer err $err"
  } else {
    puts "OBS $lname [$o xMin] [$o yMin] [$o xMax] [$o yMax]"
  }
}
exit
