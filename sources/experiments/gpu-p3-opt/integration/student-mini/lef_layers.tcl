set db [odb::dbDatabase_create]
odb::read_lef $db /home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/lef/sky130_fd_sc_hd_merged.lef
set tech [$db getTech]
puts "tech [$tech getName]"
foreach l [$tech getLayers] { puts "LAYER [$l getName] type [$l getType]" }
exit
