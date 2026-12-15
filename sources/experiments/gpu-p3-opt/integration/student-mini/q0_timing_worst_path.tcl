read_liberty /home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty /mnt/d/student-mini-v1-gpu-resign/work/macros/out/vortex_sp_64x128_w8/vortex_sp_64x128_w8_TT_1p8V_25C.lib
read_db $env(Q0_ODB)
read_sdc $env(Q0_SDC)
source /home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/setRC.tcl
set_propagated_clock [all_clocks]
read_spef $env(Q0_SPEF)
puts "=== WORST R2R ==="
report_checks -path_delay max -from [all_registers -clock_pins] -to [all_registers -data_pins] -group_path_count 5 -format full_clock_expanded -fields {inst pin net} -digits 3
puts "=== WORST ALL ==="
report_checks -path_delay max -group_path_count 5 -format full_clock_expanded -fields {inst pin net} -digits 3
exit
