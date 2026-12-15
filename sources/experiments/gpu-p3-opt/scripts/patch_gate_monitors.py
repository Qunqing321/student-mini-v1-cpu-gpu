from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()

# 1) fetch-stage monitor
anchor = "assign fetch_perf[43-:44] = perf_fetch_stalls;"
assert s.count(anchor) == 1
fetch_mon = anchor + """
									integer dbg_fetch_mon = 0;
									always @(posedge clk) begin
										if (!reset && (dbg_fetch_mon < 200) &&
										    (icache_req_valid ||
										     mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.g_cores[_gv_core_id_1].core.fetch_icache_if[_mbase_icache_bus_if].req_valid ||
										     mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.g_cores[_gv_core_id_1].core.fetch_icache_if[_mbase_icache_bus_if].rsp_valid ||
										     mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.g_cores[_gv_core_id_1].core.fetch_if.valid)) begin
											$display("FETCH_DBG sched_v=%b sched_r=%b req_v=%b req_r=%b f_v=%b f_r=%b rsp_v=%b rsp_r=%b addr=%h",
												icache_req_valid, icache_req_ready,
												mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.g_cores[_gv_core_id_1].core.fetch_icache_if[_mbase_icache_bus_if].req_valid,
												mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.g_cores[_gv_core_id_1].core.fetch_icache_if[_mbase_icache_bus_if].req_ready,
												mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.g_cores[_gv_core_id_1].core.fetch_if.valid,
												mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.g_cores[_gv_core_id_1].core.fetch_if.ready,
												mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.g_cores[_gv_core_id_1].core.fetch_icache_if[_mbase_icache_bus_if].rsp_valid,
												mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.g_cores[_gv_core_id_1].core.fetch_icache_if[_mbase_icache_bus_if].rsp_ready,
												mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.g_cores[_gv_core_id_1].core.fetch_icache_if[_mbase_icache_bus_if].req_data);
											dbg_fetch_mon <= dbg_fetch_mon + 1;
										end
									end
"""
s = s.replace(anchor, fetch_mon, 1)

# 2) cache-cluster input monitor (socket -> icache cluster)
anchor2 = "assign core_bus_tmp_if[j].rsp_ready = mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.icache_phys_bus_if[((j * NUM_REQS) + i) + _mbase_core_bus_if].rsp_ready;"
assert s.count(anchor2) == 1
cc_mon = anchor2 + """
									integer dbg_cc_mon = 0;
									always @(posedge clk) begin
										if (!reset && (dbg_cc_mon < 100) &&
										    (core_bus_tmp_if[j].req_valid || core_bus_tmp_if[j].rsp_valid)) begin
											$display("CC_IN_DBG req_v=%b req_r=%b rsp_v=%b rsp_r=%b addr=%h",
												core_bus_tmp_if[j].req_valid, core_bus_tmp_if[j].req_ready,
												core_bus_tmp_if[j].rsp_valid, core_bus_tmp_if[j].rsp_ready,
												core_bus_tmp_if[j].req_data[81-:30]);
											dbg_cc_mon <= dbg_cc_mon + 1;
										end
									end
"""
s = s.replace(anchor2, cc_mon, 1)

# 3) cache-core monitor (VX_cache core side and miss/mem side)
anchor3 = "assign per_bank_core_req_fire = per_bank_core_req_valid & per_bank_mem_req_ready;"
assert s.count(anchor3) == 2
gc_mon = anchor3 + """
											integer dbg_gc_mon = 0;
											always @(posedge clk) begin
												if (!reset && (dbg_gc_mon < 200) &&
												    (core_req_valid[0] || core_rsp_valid[0] ||
												     per_bank_mem_req_valid[0] || per_bank_mem_rsp_valid[0])) begin
													$display("GCACHE_DBG core_v=%b core_r=%b pb_v=%b mem_v=%b mem_r=%b rsp_v=%b rsp_r=%b addr=%h tag=%h",
														core_req_valid[0], core_req_ready[0],
														per_bank_core_req_valid[0],
														per_bank_mem_req_valid[0], per_bank_mem_req_ready[0],
														core_rsp_valid[0], core_rsp_ready[0],
														core_req_addr[29:0], core_req_tag[2:0]);
													dbg_gc_mon <= dbg_gc_mon + 1;
												end
											end
"""
s = s.replace(anchor3, gc_mon, 1)  # first occurrence = icache

# 4) socket pass-through monitor (core -> socket)
anchor4 = "assign icache_phys_bus_if[i].req_valid = per_core_icache_bus_if[i].req_valid;"
assert s.count(anchor4) == 1
sock_mon = anchor4 + """
							integer dbg_sock_mon = 0;
							always @(posedge clk) begin
								if (!reset && (dbg_sock_mon < 100) &&
								    (per_core_icache_bus_if[i].req_valid || icache_phys_bus_if[i].req_valid ||
								     icache_phys_bus_if[i].rsp_valid)) begin
									$display("SOCK_IF_DBG req_v=%b req_r=%b phys_v=%b phys_r=%b rsp_v=%b rsp_r=%b addr=%h",
										per_core_icache_bus_if[i].req_valid, per_core_icache_bus_if[i].req_ready,
										icache_phys_bus_if[i].req_valid, icache_phys_bus_if[i].req_ready,
										icache_phys_bus_if[i].rsp_valid, icache_phys_bus_if[i].rsp_ready,
										icache_phys_bus_if[i].req_data[81-:30]);
									dbg_sock_mon <= dbg_sock_mon + 1;
								end
							end
"""
s = s.replace(anchor4, sock_mon, 1)

p.write_text(s)
print('monitors installed')
