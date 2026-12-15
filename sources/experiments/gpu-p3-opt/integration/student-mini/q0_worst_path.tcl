read_liberty /home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_liberty /mnt/d/student-mini-v1-gpu-resign/work/macros/out/vortex_sp_64x128_w8/vortex_sp_64x128_w8_TT_1p8V_25C.lib
read_db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-shift-q0/6_final.odb
read_sdc /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-shift-q0/6_final.sdc
source /home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/setRC.tcl
set_propagated_clock [all_clocks]
read_spef /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-shift-q0/6_final.spef
puts "=== WORST R2R ==="
report_checks -path_delay max -from [all_registers -clock_pins] -to [all_registers -data_pins] -group_path_count 5 -format full_clock_expanded -fields {inst pin net} -digits 3
puts "=== WORST ALL ==="
report_checks -path_delay max -group_path_count 5 -format full_clock_expanded -fields {inst pin net} -digits 3
exit
