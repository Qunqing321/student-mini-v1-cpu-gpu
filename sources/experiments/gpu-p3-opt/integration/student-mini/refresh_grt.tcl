# Refresh global routing in a fresh process on the ECO-repaired database: any net whose detailed
# wire was intentionally dropped by the ECO (q1 critical-net direct guides) gets a concrete global
# route from its updated guides before detailed routing.
read_db $env(STUDENT_MINI_ODB)
set max_layer $env(STUDENT_MINI_MAX_LAYER)
set_routing_layers -signal met1-$max_layer -clock met3-$max_layer
global_route -allow_congestion
write_db $env(STUDENT_MINI_OUT)
puts "STUDENT_MINI_GRT_REFRESH_DONE"
exit
