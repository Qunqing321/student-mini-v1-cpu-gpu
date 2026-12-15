read_db /mnt/e/routed10_eco_psm/6_1_fill_eco_psm.odb
set block [ord::get_db_block]
set hold [$block findInst hold1970]
set hb [$hold getBBox]
puts "HOLD orient=[$hold getOrient] loc=[$hold getLocation] bbox=([$hb xMin],[$hb yMin])-([$hb xMax],[$hb yMax])"
foreach nm {VPWR VGND A X} {
  set it [$hold findITerm $nm]
  set b [$it getBBox]
  puts "HOLD_IT $nm bbox=([$b xMin],[$b yMin])-([$b xMax],[$b yMax])"
}
foreach netname {VDD VSS} {
  set net [$block findNet $netname]
  set nmet5 0; set nm4m5 0; set nbox 0
  foreach sw [$net getSWires] {
    foreach sb [$sw getWires] {
      incr nbox
      if {[$sb isVia]} {
        set tv [$sb getTechVia]
        if {$tv ne "NULL"} {
          if {[$tv getName] eq "M4M5_PR"} { incr nm4m5 }
        }
      } else {
        set lyr [$sb getTechLayer]
        if {$lyr ne "NULL"} {
          if {[$lyr getName] eq "met5"} { incr nmet5 }
        }
      }
    }
  }
  puts "NET $netname total_sboxes=$nbox met5_box=$nmet5 m4m5_techvia=$nm4m5"
}
puts "SAVED_INSPECT_DONE"
exit
