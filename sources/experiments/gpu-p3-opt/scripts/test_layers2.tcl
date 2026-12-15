read_db $env(STUDENT_MINI_ODB)
if {[catch {set_routing_layers -signal li1-met4} e]} { puts "ERR $e" } else { puts "OK li1-met4" }
if {[catch {set_routing_layers -signal met1-met4} e]} { puts "ERR2 $e" } else { puts "OK met1-met4" }
