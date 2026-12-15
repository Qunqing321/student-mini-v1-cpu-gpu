puts "=== write_def ==="
if {[catch {help write_def} err]} { puts $err }
puts "=== write_db ==="
if {[catch {help write_db} err]} { puts $err }
exit
