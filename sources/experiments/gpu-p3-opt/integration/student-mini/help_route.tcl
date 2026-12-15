puts "=== global_route ==="
if {[catch {help global_route} err]} { puts $err }
puts "=== detailed_route ==="
if {[catch {help detailed_route} err]} { puts $err }
puts "=== repair_antennas ==="
if {[catch {help repair_antennas} err]} { puts $err }
exit
