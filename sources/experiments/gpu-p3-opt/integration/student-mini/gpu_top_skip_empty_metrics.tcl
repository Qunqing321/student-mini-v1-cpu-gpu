# PRE_RESIZE / PRE_DETAIL_PLACE hook of the four-quadrant GPU top: before CTS the top level holds
# only the four hardened blocks (no standard cell), and ORFS report_metrics then fails on
# sta::max_slew_check_slack_limit (no slew check -> NaN, "domain error").  Skip the metrics report
# of such a stage only; every stage from CTS on (with clock buffers) reports normally.
# The top-level resizer can insert buffers at the midpoint of two block pins,
# which lies inside a hardened block bbox; detailed placement then fails
# (wire10, buffer 16 at x~174 um inside q0).  Move any such non-block cell to
# the free vertical channel between the left and right quadrants at the same y
# before detailed placement; the channel is 109.48 um wide.
set student_mini_block_bboxes {
  {15640 15640 3644120 3644120}
  {3753600 15640 7382080 3644120}
  {15640 3753600 3644120 7382080}
  {3753600 3753600 7382080 7382080}
}
set student_mini_db_block [ord::get_db_block]
foreach inst [$student_mini_db_block getInsts] {
  if {[[$inst getMaster] getType] eq "BLOCK"} { continue }
  set ib [$inst getBBox]
  set cx [expr {([$ib xMin] + [$ib xMax]) / 2}]
  set cy [expr {([$ib yMin] + [$ib yMax]) / 2}]
  foreach bb $student_mini_block_bboxes {
    lassign $bb x0 y0 x1 y1
    if {$cx >= $x0 && $cx <= $x1 && $cy >= $y0 && $cy <= $y1} {
      set nx [expr {$x1 + 54740}]
      if {$nx > 7390000} { set nx [expr {$x0 - 54740}] }
      $inst setLocation $nx $cy
      $inst setPlacementStatus PLACED
      puts "STUDENT_MINI_TOP_MOVE_OUT_OF_BLOCK [$inst getName] -> $nx $cy"
      break
    }
  }
}
set student_mini_std_cells 0
foreach inst [$student_mini_db_block getInsts] {
  if {[[$inst getMaster] getType] ne "BLOCK"} { incr student_mini_std_cells }
}
if {$student_mini_std_cells == 0} {
  puts "STUDENT_MINI_TOP_NO_STD_CELLS: report_metrics skipped in this stage"
  set ::env(SKIP_REPORT_METRICS) 1
}
