# Useful-skew step of the post-route ECO (sourced by post_route_eco_ctx.tcl after the setup/hold repair,
# inside incremental global routing): a flip-flop whose register-to-register setup path still fails but
# whose own outgoing paths have setup margin and whose incoming paths have hold margin is clocked later
# through a clock delay cell inserted between its clock leaf net and its clock pin (the flops of one leaf
# net share one cell).  Candidate cells are tried from the largest delay down; the first cell that
# improves the group's worst setup slack by >= 0.01 ns while keeping hold/output margins is kept.
# Logic is unchanged (clock buffering only).
# Pin slacks are read directly from the OpenSTA pin properties (slack_max/slack_min), which match the
# worst find_timing_paths slack and avoid one full path search per pin/angle (a 10x speedup on the
# 90-230k-cell blocks).
# useful_skew {q_margin hold_margin target}: endpoints with setup slack below target (ns) are candidates
# (the global-route estimate reads optimistic against the routed SPEF); returns the number of flops moved.

proc us_worst {pin kind dir} {
  set prop [expr {$kind eq "max" ? "slack_max" : "slack_min"}]
  set v [get_property $pin $prop]
  if {$v eq "" || $v eq "INF" || $v eq "-INF"} { return 1e9 }
  return $v
}

proc us_power {block inst} {
  foreach it [$inst getITerms] {
    set type [[$it getMTerm] getSigType]
    if {$type eq "POWER"} { $it connect [$block findNet VDD] } elseif {$type eq "GROUND"} { $it connect [$block findNet VSS] }
  }
}

proc us_place {block master name leaf net use cx cy} {
  set buf [odb::dbInst_create $block $master $name]
  $buf setLocation $cx $cy
  $buf setPlacementStatus PLACED
  us_power $block $buf
  [$buf findITerm A] connect $leaf
  [$buf findITerm X] connect $net
  foreach m $use { set t [lindex $m 1]; $t disconnect; $t connect $net }
  return $buf
}

proc us_group_slacks {use} {
  set s 1e9; set h 1e9; set qmin 1e9
  foreach m $use {
    set dp [lindex $m 5]
    set s [expr {min($s, [us_worst $dp max to])}]
    set h [expr {min($h, [us_worst $dp min to])}]
    foreach pin [lindex $m 6] { set qmin [expr {min($qmin, [us_worst $pin max from])}] }
  }
  return [list $s $h $qmin]
}

proc useful_skew {q_margin hold_margin target} {
  set block [ord::get_db_block]
  set groups [dict create]
  set seen 0; set internal 0
  set ends [lmap p [find_timing_paths -path_delay max -group_path_count 5000 -endpoint_path_count 1 -slack_max $target] {
    list [get_full_name [get_property $p startpoint]] [get_property $p endpoint] [get_property $p slack]
  }]
  foreach e $ends {
    lassign $e sp ep_pin slack
    set ep [get_full_name $ep_pin]
    set cut [string last / $ep]
    incr seen
    # Port-launched paths (e.g. a chip input or a block boundary crossing cut by the block context) have an
    # endpoint flop inside the block too; delaying its capture clock helps those chip paths as well and the
    # hold/outgoing-slack guards below still apply.  Only the endpoint must be a register D pin.
    if {$cut < 0 || [string range $ep [expr {$cut + 1}] end] ne "D"} { continue }
    incr internal
    set db_inst [sta::sta_to_db_inst [get_cells -of_objects $ep_pin]]
    if {$db_inst eq "NULL"} { puts "STUDENT_MINI_ECO_USEFUL_SKEW_NOINST $ep"; continue }
    set ck_iterm [$db_inst findITerm CLK]
    if {$ck_iterm eq "NULL" || [$ck_iterm getNet] eq "NULL"} { puts "STUDENT_MINI_ECO_USEFUL_SKEW_NOCLK $ep"; continue }
    set outs [lmap it [$db_inst getITerms] { if {[$it isOutputSignal]} { [$it getMTerm] getName } else { continue } }]
    set name [$db_inst getName]
    set d_pin [get_pins $name/D]
    set qpins {}
    set qs 1e9
    foreach o $outs { set po [get_pins $name/$o]; lappend qpins $po; set qs [expr {min($qs, [us_worst $po max from])}] }
    set hs [us_worst $d_pin min to]
    set need [expr {$target - $slack}]
    set allow [expr {min($qs - $q_margin, $hs - $hold_margin)}]
    if {$allow < 0.05} { puts "STUDENT_MINI_ECO_USEFUL_SKEW_SKIP $name need=[format %.3f $need] q=[format %.3f $qs] hold=[format %.3f $hs]"; continue }
    dict lappend groups [[$ck_iterm getNet] getName] [list $db_inst $ck_iterm $need $allow $outs $d_pin $qpins]
  }
  puts "STUDENT_MINI_ECO_USEFUL_SKEW_CANDIDATES violating=$seen internal=$internal groups=[dict size $groups]"
  # Candidate clock delay cells ordered from the largest to the smallest clock skew gain.  The second value is a
  # conservative upper bound on the setup improvement (routed/clock-load aware, calibrated on q0/q1 runs; the
  # liberty arc delays are 0.14/0.24/0.25/0.27/0.31/0.54/0.60 ns, and clock-leaf loads reduce dlygate4sd2 to ~0.20).
  # If a cell's bound fits the group's allowed delay (min outgoing setup margin, incoming hold margin) it is tried
  # first; in the normal case it passes and only one estimate_parasitics is spent on the group instead of up to 7.
  set cand {{sky130_fd_sc_hd__dlygate4sd3_1 0.68} {sky130_fd_sc_hd__clkdlybuf4s50_1 0.60}
            {sky130_fd_sc_hd__clkdlybuf4s25_1 0.36} {sky130_fd_sc_hd__clkdlybuf4s18_1 0.30}
            {sky130_fd_sc_hd__clkdlybuf4s15_1 0.29} {sky130_fd_sc_hd__dlygate4sd2_1 0.23}
            {sky130_fd_sc_hd__clkbuf_1 0.18}}
  set moved 0
  set k 0
  dict for {leaf_name members} $groups {
    set leaf [$block findNet $leaf_name]
    set allow [tcl::mathfunc::min {*}[lmap m $members { lindex $m 3 }]]
    set need [tcl::mathfunc::max {*}[lmap m $members { lindex $m 2 }]]
    set use $members
    if {$need > $allow} {
      set use [lmap m $members { if {[lindex $m 3] >= $need} { set m } else { continue } }]
      if {![llength $use]} { set use $members }
    }
    set sx 0; set sy 0
    foreach m $use { lassign [[lindex $m 0] getLocation] x y; incr sx $x; incr sy $y }
    set cx [expr {$sx / [llength $use]}]; set cy [expr {$sy / [llength $use]}]
    lassign [us_group_slacks $use] before_setup before_hold before_q
    incr k
    while {[$block findNet "useful_skew_net_$k"] ne "NULL" || [$block findInst "useful_skew_$k"] ne "NULL"} { incr k }
    set net [odb::dbNet_create $block "useful_skew_net_$k"]
    $net setSigType CLOCK
    set kept ""
    set order {}
    set first ""
    foreach c $cand {
      if {$first eq "" && [lindex $c 1] <= $allow} { set first [lindex $c 0] }
    }
    if {$first eq ""} { set first sky130_fd_sc_hd__clkbuf_1 }
    lappend order $first
    foreach c $cand {
      if {[lindex $c 0] ne $first} { lappend order [lindex $c 0] }
    }
    foreach master_name $order {
      set master [[ord::get_db] findMaster $master_name]
      if {$master eq "NULL"} { continue }
      set buf [us_place $block $master "useful_skew_$k" $leaf $net $use $cx $cy]
      estimate_parasitics -global_routing
      lassign [us_group_slacks $use] s h q
      set ok [expr {$s > $before_setup + 0.01 && $h >= min($hold_margin, $before_hold) && $q >= min($q_margin, $before_q)}]
      foreach m $use { set t [lindex $m 1]; $t disconnect; $t connect $leaf }
      odb::dbInst_destroy $buf
      if {$ok} {
        set kept [list $master_name $s $h $q]
        break
      }
    }
    if {$kept eq ""} {
      puts "STUDENT_MINI_ECO_USEFUL_SKEW_NONE leaf=$leaf_name flops=[llength $use] setup=[format %.3f $before_setup]"
      odb::dbNet_destroy $net
      estimate_parasitics -global_routing
      continue
    }
    us_place $block [[ord::get_db] findMaster [lindex $kept 0]] "useful_skew_$k" $leaf $net $use $cx $cy
    estimate_parasitics -global_routing
    incr moved [llength $use]
    puts "STUDENT_MINI_ECO_USEFUL_SKEW leaf=$leaf_name flops=[llength $use] cell=[lindex $kept 0] setup=[format %.3f $before_setup]->[format %.3f [lindex $kept 1]] hold=[format %.3f [lindex $kept 2]] q=[format %.3f [lindex $kept 3]]"
  }
  return $moved
}
