# OpenROAD 26Q2-compatible OpenRCX extraction for the finished database.
foreach lib $env(STUDENT_MINI_LIBS) { read_liberty $lib }
read_db $env(STUDENT_MINI_ODB)
source $env(STUDENT_MINI_PLATFORM_DIR)/setRC.tcl
define_process_corner -ext_model_index 0 X
extract_parasitics -ext_model_file $env(STUDENT_MINI_PLATFORM_DIR)/rcx_patterns.rules
write_spef $env(STUDENT_MINI_SPEF)
puts "STUDENT_MINI_SPEF_COMPLETE $env(STUDENT_MINI_SPEF)"
