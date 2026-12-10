# Final antenna audit of the routed top database (no repair, no routing).
read_db $env(STUDENT_MINI_ODB)
set count [check_antennas -report_file $env(STUDENT_MINI_ANT)]
puts "FINAL_ANTENNA $count"
exit
