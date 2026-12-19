puts "ODB_COMMANDS"
puts [lsort [info commands odb::*]]
puts "DB_COMMANDS"
puts [lsort [info commands db*]]
exit
