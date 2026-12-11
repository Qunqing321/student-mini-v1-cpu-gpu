# Full-SoC physical top constraints.
# The CPU cut (cpu_student_mini_physical_top_asic/nanosw) is signed off at
# 10 ns / 100 MHz.  The full SoC contains the merged 2048x32 SRAM macros and
# their negative-edge read path plus a much larger clock tree; the routed
# as-built full-SoC top closes at 12 ns / 83.3 MHz (worst reg-to-reg and
# SRAM-to-DFI output paths are reported in 6_finish.rpt).
set clk_period 12.000
create_clock -name core_clock -period $clk_period [get_ports sys_clk]
# OpenSTA supports collection filters but not Synopsys remove_from_collection.
set data_inputs [get_ports -filter "direction == input && name != sys_clk" *]
set_input_delay 0.5 -clock core_clock $data_inputs
set_output_delay 0.5 -clock core_clock [all_outputs]

# asic_reset_i is asynchronous; its recovery/removal are not timed data paths.
set_false_path -from [get_ports asic_reset_i]
