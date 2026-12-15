# PRE_GLOBAL_ROUTE hook for the hierarchical GPU top.  The partition top has
# only ~1k top-level cells but long chip-I/O/block-to-block nets; skipping the
# ORFS post-GRT repair leaves those nets unbuffered (the DRT then reports
# ~106k violations).  Run repair_design here, before global routing, move any
# buffer placed inside a hardened block to the free channel, and legalize.
source /mnt/d/student-mini-v1-gpu-resign/integration/student-mini/grt_allow_congestion.tcl
if {[info exists ::env(DONT_USE_CELLS)] && $::env(DONT_USE_CELLS) ne ""} {
  set_dont_use $::env(DONT_USE_CELLS)
}
estimate_parasitics -placement
set _rd_args {}
if {[info exists ::env(CAP_MARGIN)] && $::env(CAP_MARGIN) ne ""} { lappend _rd_args -cap_margin $::env(CAP_MARGIN) }
if {[info exists ::env(SLEW_MARGIN)] && $::env(SLEW_MARGIN) ne ""} { lappend _rd_args -slew_margin $::env(SLEW_MARGIN) }
repair_design {*}$_rd_args
source /mnt/d/student-mini-v1-gpu-resign/integration/student-mini/gpu_top_skip_empty_metrics.tcl
detailed_placement
check_placement
puts "STUDENT_MINI_TOP_PRE_GRT_REPAIR_DONE"
