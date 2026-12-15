set db [odb::dbDatabase_create]
odb::read_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.oldoutward.odb
set block [[$db getChip] getBlock]
foreach inst [$block getInsts] {
  if {[string match *tag_store*dp_ram_asic*g_vortex_dp_80x64_w4.u_macro [$inst getName]]} {
    set m [$inst getMaster]
    set obs [$m getObstructions]
    puts "INST loc [$inst getLocation] OBS [llength $obs]"
    set i 0
    foreach o $obs {
      incr i
      if {$i > 4} break
      puts "  OBS [[$o getTechLayer] getName] [$o xMin] [$o yMin] [$o xMax] [$o yMax]"
    }
  }
}
set net [$block findNet net17509]
puts "NET [$net getName]"
set wire [$net getWire]
if {$wire eq "NULL"} { puts "NO WIRE"; exit }
set decoder [odb::dbWireDecoder_create $wire]
set op [odb::dbWireDecoder_next $decoder]
while {$op ne "END"} {
  if {$op eq "PATH"} {
    set layer [odb::dbWireDecoder_getLayer $decoder]
    puts "PATH [$layer getName]"
    while {1} {
      set op2 [odb::dbWireDecoder_next $decoder]
      if {$op2 eq "POINT" || $op2 eq "VIA"} {
        set pt [odb::dbWireDecoder_getPoint $decoder]
        puts "  $op2 [lindex $pt 0] [lindex $pt 1]"
      } else { break }
    }
    set op $op2
  } else {
    set op [odb::dbWireDecoder_next $decoder]
  }
}
odb::dbWireDecoder_destroy $decoder
exit
