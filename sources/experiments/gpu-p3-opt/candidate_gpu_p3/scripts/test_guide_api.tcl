read_db $env(STUDENT_MINI_ODB)
set block [ord::get_db_block]
set n [$block findNet net50126]
puts "NET $n"
if {[catch {set g [$n getGuide]} e]} {
  puts "GETGUIDE_ERR $e"
} else {
  puts "GUIDE $g"
  if {[catch {$g destroy} e2]} { puts "DESTROY_ERR $e2" } else { puts "DESTROY_OK" }
}
puts "COMMANDS_BEGIN"
foreach c [info commands] { if {[string match *uide* $c]} { puts $c } }
puts "COMMANDS_END"
