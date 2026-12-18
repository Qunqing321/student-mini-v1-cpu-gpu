# Top-level post-route ECO: relocate the two vertically spread reset chain buffers
# place1153 (y=6155um) and place1152 (y=4958um) next to place1151 (y=3748um) near the
# q2 reset port / central channel.  The long net1153 (1.811ns) and net1152 (0.334ns)
# collapse to short local wires; net16 (wire16 -> place1153) is re-routed by GRT.
# Guides of untouched nets are restored verbatim after global_route -end_incremental
# (same reason as post_route_eco_ctx.tcl: GRT re-encoding can drop a guide layer).
read_db $env(STUDENT_MINI_ODB)
set block [ord::get_db_block]
set max_layer $env(STUDENT_MINI_MAX_LAYER)
set_routing_layers -signal met1-$max_layer -clock met3-$max_layer

proc eco_guide_record {net} {
  set sig ""
  set data {}
  foreach g [$net getGuides] {
    set b [$g getBox]
    set lay [$g getLayer]
    set vl [$g getViaLayer]
    set ln [$lay getName]
    if {$vl eq "NULL"} { set vln NULL } else { set vln [$vl getName] }
    set cong 0; set jump 0; set conn 0
    catch {set cong [$g isCongested]}
    catch {set jump [$g isJumper]}
    catch {set conn [$g isConnectedToTerm]}
    foreach v {cong jump conn} {
      if {![string is boolean -strict [set $v]]} { set $v 0 } else { set $v [expr {[set $v] ? 1 : 0}] }
    }
    set x0 [$b xMin]; set y0 [$b yMin]; set x1 [$b xMax]; set y1 [$b yMax]
    append sig "$ln|$vln|$x0|$y0|$x1|$y1|$cong|$jump|$conn;"
    lappend data [list $lay $vl $x0 $y0 $x1 $y1 $cong $jump $conn]
  }
  return [list $sig $data]
}
array set eco_guide_sig {}
array set eco_guide_data {}
foreach net [$block getNets] {
  if {[$net isSpecial]} { continue }
  if {[llength [$net getGuides]] == 0} { continue }
  set nm [$net getName]
  lassign [eco_guide_record $net] sig data
  set eco_guide_sig($nm) $sig
  set eco_guide_data($nm) $data
}
puts "TOP_GUIDE_SNAP nets=[array size eco_guide_sig]"

global_route -start_incremental -allow_congestion

# occupancy of every row from all std cells
array set occ {}
foreach i [$block getInsts] {
  if {[[$i getMaster] isBlock]} { continue }
  set ib [$i getBBox]
  lappend occ([$ib yMin]) [list [$ib xMin] [$ib xMax]]
}
foreach k [array names occ] { set occ($k) [lsort -real -index 0 $occ($k)] }

proc find_free_site {row px py occName site_w cw} {
  upvar 1 $occName occ
  set rb [$row getBBox]
  set rx0 [$rb xMin]; set rx1 [$rb xMax]; set ry0 [$rb yMin]
  set ints {}
  if {[info exists occ($ry0)]} { set ints $occ($ry0) }
  set prev $rx0; set bestx ""; set bestdx 1e30
  foreach iv $ints {
    set x0 [lindex $iv 0]; set x1 [lindex $iv 1]
    if {$x1 <= $rx0} { continue }
    if {$x0 >= $rx1} { break }
    if {$x0 < $rx0} { set x0 $rx0 }
    if {$x1 > $rx1} { set x1 $rx1 }
    if {$x0 - $prev >= $cw} {
      set gap_end $x0
      set lo [expr {$rx0 + int(ceil(($prev - $rx0) / double($site_w))) * $site_w}]
      if {$lo < $prev} { set lo [expr {$lo + $site_w}] }
      set hi [expr {$rx0 + int(floor(($gap_end - $cw - $rx0) / double($site_w))) * $site_w}]
      if {$hi >= $lo} {
        set pref $px
        if {$pref < $lo} { set pref $lo }
        if {$pref > $hi} { set pref $hi }
        set cand [expr {$rx0 + int(round(($pref - $rx0) / double($site_w))) * $site_w}]
        if {$cand < $lo} { set cand $lo }
        if {$cand > $hi} { set cand $hi }
        set dx [expr {abs($cand - $px)}]
        if {$dx < $bestdx} { set bestdx $dx; set bestx $cand }
      }
    }
    if {$x1 > $prev} { set prev $x1 }
  }
  if {$rx1 - $prev >= $cw} {
    set lo [expr {$rx0 + int(ceil(($prev - $rx0) / double($site_w))) * $site_w}]
    if {$lo < $prev} { set lo [expr {$lo + $site_w}] }
    set hi [expr {$rx0 + int(floor(($rx1 - $cw - $rx0) / double($site_w))) * $site_w}]
    if {$hi >= $lo} {
      set pref $px
      if {$pref < $lo} { set pref $lo }
      if {$pref > $hi} { set pref $hi }
      set cand [expr {$rx0 + int(round(($pref - $rx0) / double($site_w))) * $site_w}]
      if {$cand < $lo} { set cand $lo }
      if {$cand > $hi} { set cand $hi }
      set dx [expr {abs($cand - $px)}]
      if {$dx < $bestdx} { set bestdx $dx; set bestx $cand }
    }
  }
  if {$bestx eq ""} { return {} }
  return [list $bestx $ry0 [$row getOrient]]
}

set snap [dict create]
foreach i [$block getInsts] {
  dict set snap [$i getName] [list [$i getLocation] [$i getOrient] [[$i getMaster] getName]]
}

# Move the two chain buffers next to place1151 near the q2 bottom-edge reset ports.
set moved {}
set targets {{place1153 4002000 3748000} {place1152 4006000 3748000}}
foreach t $targets {
  lassign $t iname tx ty
  set inst [$block findInst $iname]
  if {$inst eq "NULL"} { error "instance $iname not found" }
  set master [$inst getMaster]
  set cw [$master getWidth]
  set site_w [[[lindex [$block getRows] 0] getSite] getWidth]
  set rows {}
  foreach row [$block getRows] {
    set rb [$row getBBox]
    if {[$rb xMax] - [$rb xMin] < $cw} { continue }
    set dx [expr {$tx < [$rb xMin] ? [$rb xMin] - $tx : ($tx > [$rb xMax] ? $tx - [$rb xMax] : 0)}]
    set dy [expr {$ty < [$rb yMin] ? [$rb yMin] - $ty : ($ty > [$rb yMax] ? $ty - [$rb yMax] : 0)}]
    lappend rows [list [expr {$dx * $dx + $dy * $dy}] $row]
  }
  set rows [lsort -real -index 0 $rows]
  set chosen ""
  foreach rinfo [lrange $rows 0 200] {
    lassign $rinfo d row
    set site [find_free_site $row $tx $ty occ $site_w $cw]
    if {[llength $site] > 0} { set chosen $site; break }
  }
  if {[llength $chosen] == 0} { error "no free site for $iname" }
  lassign $chosen bx by borient
  $inst setOrient $borient
  $inst setLocation $bx $by
  $inst setPlacementStatus PLACED
  lappend occ($by) [list $bx [expr {$bx + $cw}]]
  set occ($by) [lsort -real -index 0 $occ($by)]
  lappend moved [list $iname $bx $by $borient]
  puts "TOP_MOVED $iname -> $bx $by $borient"
}
check_placement

set changed 0; set dropped 0; set seen [dict create]
foreach i [$block getInsts] {
  set name [$i getName]
  if {[dict exists $snap $name] && [dict get $snap $name] eq [list [$i getLocation] [$i getOrient] [[$i getMaster] getName]]} { continue }
  incr changed
  foreach it [$i getITerms] {
    set net [$it getNet]
    if {$net eq "NULL" || [$net isSpecial] || [dict exists $seen [$net getName]]} { continue }
    dict set seen [$net getName] 1
    set w [$net getWire]
    if {$w ne "NULL"} { odb::dbWire_destroy $w; incr dropped }
  }
}
puts "STUDENT_MINI_ECO_CHANGES insts=$changed dropped_routes=$dropped"
puts "TOP_CHANGED_NETS [dict size $seen]"
global_route -end_incremental -allow_congestion

set restored 0
foreach nm [array names eco_guide_sig] {
  if {[dict exists $seen $nm]} { continue }
  set net [$block findNet $nm]
  if {$net eq "NULL"} { continue }
  lassign [eco_guide_record $net] cur _
  if {$cur eq $eco_guide_sig($nm)} { continue }
  $net clearGuides
  foreach item $eco_guide_data($nm) {
    lassign $item lay vl x0 y0 x1 y1 cong jump conn
    set r [odb::new_Rect]
    odb::Rect_init $r $x0 $y0 $x1 $y1
    if {$vl eq "NULL"} { set vlg $lay } else { set vlg $vl }
    set g [odb::dbGuide_create $net $lay $vlg $r $cong]
    if {$jump} { $g setIsJumper 1 }
    if {$conn} { $g setIsConnectedToTerm 1 }
    odb::delete_Rect $r
  }
  incr restored
}
puts "TOP_GUIDES_RESTORED nets=$restored"
write_db $env(STUDENT_MINI_OUT)
puts "STUDENT_MINI_ECO_COMPLETE"
exit
