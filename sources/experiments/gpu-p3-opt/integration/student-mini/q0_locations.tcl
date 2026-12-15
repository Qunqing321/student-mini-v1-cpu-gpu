set db [odb::dbDatabase_create]
odb::read_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-shift-q0/5_2_route.odb
set chip [$db getChip]
set block [$chip getBlock]
foreach inst [$block getInsts] {
  set name [$inst getName]
  if {[string match *g_vortex_sp_64x128_w8.u_macro $name]} {
    puts "MACRO $name [$inst getLocation] [$inst getBBox]"
  }
  if {[string match *core_rsp_queue*buffer_r\[39\]* $name]} {
    puts "QUEUE $name [$inst getLocation] [$inst getBBox]"
  }
  if {$name in {wire54926 wire54927 wire54928 wire49670 wire49671 wire49672 wire49673}} {
    puts "BUF $name [$inst getLocation] [$inst getBBox]"
  }
}
exit
