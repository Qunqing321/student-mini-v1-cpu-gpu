read_liberty /mnt/d/student-mini-v1-cpu-gpu-build/fullsoc-trace-routed10/eco/rootcopy/stdcell.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_00/nanosw/student_mini_cpu_rom_bank_00_typ.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_01/nanosw/student_mini_cpu_rom_bank_01_typ.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_02/nanosw/student_mini_cpu_rom_bank_02_typ.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_03/nanosw/student_mini_cpu_rom_bank_03_typ.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_04/nanosw/student_mini_cpu_rom_bank_04_typ.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_05/nanosw/student_mini_cpu_rom_bank_05_typ.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_06/nanosw/student_mini_cpu_rom_bank_06_typ.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_07/nanosw/student_mini_cpu_rom_bank_07_typ.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_08/nanosw/student_mini_cpu_rom_bank_08_typ.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_09/nanosw/student_mini_cpu_rom_bank_09_typ.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_10/nanosw/student_mini_cpu_rom_bank_10_typ.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_11/nanosw/student_mini_cpu_rom_bank_11_typ.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_12/nanosw/student_mini_cpu_rom_bank_12_typ.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_13/nanosw/student_mini_cpu_rom_bank_13_typ.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_14/nanosw/student_mini_cpu_rom_bank_14_typ.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_15/nanosw/student_mini_cpu_rom_bank_15_typ.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_16/nanosw/student_mini_cpu_rom_bank_16_typ.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_17/nanosw/student_mini_cpu_rom_bank_17_typ.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_18/nanosw/student_mini_cpu_rom_bank_18_typ.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_19/nanosw/student_mini_cpu_rom_bank_19_typ.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_20/nanosw/student_mini_cpu_rom_bank_20_typ.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_21/nanosw/student_mini_cpu_rom_bank_21_typ.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_22/nanosw/student_mini_cpu_rom_bank_22_typ.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_23/nanosw/student_mini_cpu_rom_bank_23_typ.lib
read_liberty /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_24/nanosw/student_mini_cpu_rom_bank_24_typ.lib
read_db /mnt/e/routed10_eco_psm/6_1_prefill_eco_psm.odb
read_sdc /mnt/d/student-mini-v1-cpu-gpu-build/fullsoc-trace-routed10/eco/rootcopy/5_route.sdc
source /mnt/d/student-mini-v1-cpu-gpu-build/fullsoc-trace-routed10/eco/rootcopy/setRC.tcl
set_propagated_clock [all_clocks]
puts START_EXTRACT
define_process_corner -ext_model_index 0 X
extract_parasitics -ext_model_file /mnt/d/student-mini-v1-cpu-gpu-build/fullsoc-trace-routed10/eco/rootcopy/rcx_patterns.rules
puts EXTRACT_DONE
write_spef /mnt/e/routed10_eco_psm/6_final_eco_psm.spef
puts SPEF_WRITTEN
read_spef /mnt/e/routed10_eco_psm/6_final_eco_psm.spef
puts SPEF_READ
report_checks -path_delay min -format full_clock_expanded -digits 2 > /mnt/e/routed10_eco_psm/eco_psm_hold.rpt
report_checks -path_delay max -format full_clock_expanded -digits 2 > /mnt/e/routed10_eco_psm/eco_psm_setup.rpt
puts REPORTS_DONE
report_design_area
puts ALL_DONE
exit
