read_db $env(STUDENT_MINI_ODB)
foreach cmd {
  {-signal met4-met4}
  {-signal met4-met4 -clock met4}
  {-signal met1-met4 -clock met4}
  {-clock met4}
} {
  if {[catch {set_routing_layers {*}$cmd} e]} { puts "CMD $cmd ERR $e" } else { puts "CMD $cmd OK" }
}
