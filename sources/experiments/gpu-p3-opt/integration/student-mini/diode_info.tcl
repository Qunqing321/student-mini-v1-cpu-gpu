set db [odb::dbDatabase_create]
odb::read_db $db /mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.odb
set chip [$db getChip]
set block [$chip getBlock]
set net [$block findNet net17509]
set n 0
foreach it [$net getITerms] {
  set inst [$it getInst]
  set name [$inst getName]
  if {[string match ANTENNA_* $name]} {
    set loc [$inst getLocation]
    puts "DIODE $name $loc"
    incr n
    if {$n >= 10} break
  }
}
set macro [$block findInst core.g_clusters\[0\].cluster.g_sockets\[0\].socket.icache.g_cache_wrap\[0\].cache_wrap.g_cache.cache.g_banks\[0\].bank.cache_tags.tag_store.g_asic.dp_ram_asic.g_vortex_dp_80x64_w4.u_macro]
puts "MACRO [$macro getLocation] [$macro getBBox]"
exit
