set db [odb::dbDatabase_create]
odb::read_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.oldoutward.odb
set chip [$db getChip]
set block [$chip getBlock]
foreach inst [$block getInsts] {
  set name [$inst getName]
  if {[string match *tag_store*dp_ram_asic*g_vortex_dp_80x64_w4.u_macro $name]} {
    set m [$inst getMaster]
    puts "INST $name loc [$inst getLocation] orient [$inst getOrient]"
    set bb [$inst getBBox]
    puts "  bbox [$bb xMin] [$bb yMin] [$bb xMax] [$bb yMax]"
    set mbb [$m getBBox]
    puts "  master [$m getName] [$mbb xMin] [$mbb yMin] [$mbb xMax] [$mbb yMax]"
    set obs [$m getObstructions]
    puts "  OBS count [llength $obs]"
    foreach o $obs {
      set bb [$o getBBox]
      puts "    obs layer [[$o getLayer] getName] [$bb xMin] [$bb yMin] [$bb xMax] [$bb yMax]"
    }
    foreach mpin [$m getMPins] {
      if {[[$mpin getMTerm] getName] eq "vssd1"} {
        puts "  vssd1"
        foreach g [$mpin getGeometry] {
          set bb [$g getBBox]
          puts "    layer [[$g getLayer] getName] [$bb xMin] [$bb yMin] [$bb xMax] [$bb yMax]"
        }
      }
    }
  }
}
set net [$block findNet net17509]
puts "NET net17509"
set wire [$net getWire]
if {$wire ne "NULL"} {
  set decoder [odb::dbWireDecoder_create $wire]
  while {[set op [odb::dbWireDecoder_next $decoder]] ne "END"} {
    if {$op eq "PATH"} {
      set layer [odb::dbWireDecoder_getLayer $decoder]
      puts "  path layer [$layer getName]"
      while {[set op2 [odb::dbWireDecoder_next $decoder]] in {POINT VIA}} {
        set pt [odb::dbWireDecoder_getPoint $decoder]
        puts "    $op2 [lindex $pt 0] [lindex $pt 1]"
      }
    }
  }
  odb::dbWireDecoder_destroy $decoder
}
exit
