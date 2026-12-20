
read_db /home/qunqing/routed10_eco/test_incr_grt_out.odb
set block [ord::get_db_block]
set tech [ord::get_db_tech]
set l_li1 [$tech findLayer li1]
set l_m1 [$tech findLayer met1]
set l_m2 [$tech findLayer met2]
set v_l1m1 [$tech findVia L1M1_PR_MR]
set v_m1m2 [$tech findVia M1M2_PR]

proc encode_path {netname pts_spec} {
  global block tech l_li1 l_m1 l_m2 v_l1m1 v_m1m2
  set net [$block findNet $netname]
  if {$net eq "NULL"} { puts "NO_NET $netname"; return 0 }
  puts "NET $netname"
  set its {}
  foreach it [$net getITerms] {
    set iname [[$it getInst] getName]
    set mname [[$it getMTerm] getName]
    puts "  TERM $iname/$mname"
    lappend its $it
  }
  set wire [odb::dbWire_create $net]
  set enc [odb::dbWireEncoder]
  $enc begin $wire
  # first path starts on li1
  $enc newPath $l_li1 ROUTED
  foreach step $pts_spec {
    lassign $step kind a b c
    if {$kind eq "pt"} {
      set rc [catch {$enc addPoint $a $b} m]
      if {$rc} { puts "  ERR addPoint $a $b $m"; return 0 }
    } elseif {$kind eq "via"} {
      set rc [catch {$enc addTechVia $a} m]
      if {$rc} { puts "  ERR addTechVia $m"; return 0 }
    } elseif {$kind eq "iterm"} {
      set rc [catch {$enc addITerm $a} m]
      if {$rc} { puts "  ERR addITerm $m"; return 0 }
    }
  }
  set rc [catch {$enc end} m]
  if {$rc} { puts "  ERR end $m"; return 0 }
  puts "  OK wire=[$net getWire]"
  return 1
}

set net1 {boundary_VexRiscv.dataCache_1._zz_ways_0_datasymbol_read\[1\]}
set net2 net1969

# find iterms by pin name
proc get_iterm_by_mterm {netname mterm} {
  global block
  set net [$block findNet $netname]
  foreach it [$net getITerms] {
    set mname [[$it getMTerm] getName]
    if {$mname eq $mterm} { return $it }
  }
  return NULL
}
set it1Q [get_iterm_by_mterm $net1 Q]
set it1A [get_iterm_by_mterm $net1 A]
set it2X [get_iterm_by_mterm $net2 X]
set it2D [get_iterm_by_mterm $net2 D]
puts "ITERMS it1Q=$it1Q it1A=$it1A it2X=$it2X it2D=$it2D"

set spec1 [list \
  [list pt 5023660 7927950] \
  [list iterm $it1Q] \
  [list via $v_l1m1] \
  [list pt 5023890 7927950] \
  [list via $v_m1m2] \
  [list pt 5023890 7935430] \
  [list via $v_m1m2] \
  [list pt 5025300 7935430] \
  [list via $v_l1m1] \
  [list iterm $it1A] \
]
set spec2 [list \
  [list pt 5028390 7936450] \
  [list iterm $it2X] \
  [list via $v_l1m1] \
  [list pt 5029410 7936450] \
  [list via $v_m1m2] \
  [list pt 5029410 7941210] \
  [list via $v_m1m2] \
  [list pt 5025900 7941210] \
  [list via $v_l1m1] \
  [list iterm $it2D] \
]
puts "ENCODE1=[encode_path $net1 $spec1]"
puts "ENCODE2=[encode_path $net2 $spec2]"
write_db /mnt/d/student-mini-v1-cpu-gpu-build/fullsoc-trace-routed10/eco/test_enc_full.odb
puts WRITE_DONE
exit
