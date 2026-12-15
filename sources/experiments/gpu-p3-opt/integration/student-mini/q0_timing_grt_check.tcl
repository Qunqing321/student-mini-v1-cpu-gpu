read_liberty /home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty /mnt/d/student-mini-v1-gpu-resign/work/macros/out/vortex_sp_64x128_w8/vortex_sp_64x128_w8_TT_1p8V_25C.lib
read_db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-timing-q0/5_1_grt.odb
read_sdc /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-timing-q0/5_1_grt.sdc
source /home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/setRC.tcl
set_propagated_clock [all_clocks]
estimate_parasitics -global_routing
puts "=== Q0 TIMING VARIANT R2R ==="
report_checks -path_delay max -from [all_registers -clock_pins] -to [all_registers -data_pins] -group_path_count 3 -format full_clock_expanded -digits 3
exit
