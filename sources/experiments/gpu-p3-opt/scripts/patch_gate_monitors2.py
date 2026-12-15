from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()

P = 'mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.g_cores[_gv_core_id_1].core'

# --- FETCH_DBG: replace the full display block ---
start = s.index('$display("FETCH_DBG ')
end = s.index('dbg_fetch_mon <= dbg_fetch_mon + 1;', start)
head = s[:start]
tail = s[end:]
new_fetch = '''$display("FETCH_DBG sched_v=%b sched_r=%b req_v=%b req_r=%b f_v=%b f_r=%b rsp_v=%b rsp_r=%b pc=%h instr=%h addr=%h",
												icache_req_valid, icache_req_ready,
												P.fetch_icache_if[_mbase_icache_bus_if].req_valid,
												P.fetch_icache_if[_mbase_icache_bus_if].req_ready,
												P.fetch_if.valid,
												P.fetch_if.ready,
												P.fetch_icache_if[_mbase_icache_bus_if].rsp_valid,
												P.fetch_icache_if[_mbase_icache_bus_if].rsp_ready,
												P.fetch_if.data[61-:30],
												P.fetch_if.data[31-:32],
												P.fetch_icache_if[_mbase_icache_bus_if].req_data);
											'''.replace('P.', P + '.')
s = head + new_fetch + tail

# --- GCACHE_DBG: replace the full display block ---
start = s.index('$display("GCACHE_DBG ')
end = s.index('dbg_gc_mon <= dbg_gc_mon + 1;', start)
head = s[:start]
tail = s[end:]
new_gc = '''$display("GCACHE_DBG core_v=%b core_r=%b pb_v=%b mem_v=%b mem_r=%b rsp_v=%b rsp_r=%b addr=%h tag=%h mrsp=%h crsp=%h",
														core_req_valid[0], core_req_ready[0],
														per_bank_core_req_valid[0],
														per_bank_mem_req_valid[0], per_bank_mem_req_ready[0],
														core_rsp_valid[0], core_rsp_ready[0],
														core_req_addr[29:0], core_req_tag[2:0],
														per_bank_mem_rsp_data[31:0],
														core_bus2_if[0].rsp_data[34-:32]);
													'''
s = head + new_gc + tail

# --- socket arbiter monitor ---
anchor = "assign socket_arb_in_if[VX_gpu_pkg_ICACHE_MEM_ARB_IDX].req_valid = icache_mem_bus_if[0].req_valid;"
assert s.count(anchor) == 1
mon = anchor + '''
								integer dbg_arb_mon = 0;
								always @(posedge clk) begin
									if (!reset && (dbg_arb_mon < 80) &&
									    (socket_arb_in_if[VX_gpu_pkg_ICACHE_MEM_ARB_IDX].req_valid ||
									     socket_arb_in_if[VX_gpu_pkg_ICACHE_MEM_ARB_IDX].rsp_valid ||
									     socket_arb_out_if[0].req_valid || socket_arb_out_if[0].rsp_valid)) begin
										$display("SOCK_ARB iv=%b ir=%b ivr=%b oxv=%b oxr=%b orv=%b",
											socket_arb_in_if[VX_gpu_pkg_ICACHE_MEM_ARB_IDX].req_valid,
											socket_arb_in_if[VX_gpu_pkg_ICACHE_MEM_ARB_IDX].req_ready,
											socket_arb_in_if[VX_gpu_pkg_ICACHE_MEM_ARB_IDX].rsp_valid,
											socket_arb_out_if[0].req_valid,
											socket_arb_out_if[0].req_ready,
											socket_arb_out_if[0].rsp_valid);
										dbg_arb_mon <= dbg_arb_mon + 1;
									end
								end'''
s = s.replace(anchor, mon, 1)

# --- socket mem bus monitor ---
anchor = "assign mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.socket_mem_bus_if[0 + _mbase_mem_bus_if].req_valid = socket_arb_out_if[0].req_valid;"
assert s.count(anchor) == 1
mon = anchor + '''
								integer dbg_sm_mon = 0;
								always @(posedge clk) begin
									if (!reset && (dbg_sm_mon < 80) &&
									    (mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.socket_mem_bus_if[0 + _mbase_mem_bus_if].req_valid ||
									     mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.socket_mem_bus_if[0 + _mbase_mem_bus_if].rsp_valid)) begin
										$display("SOCK_MEM req_v=%b req_r=%b rsp_v=%b rsp_r=%b addr=%h",
											mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.socket_mem_bus_if[0 + _mbase_mem_bus_if].req_valid,
											mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.socket_mem_bus_if[0 + _mbase_mem_bus_if].req_ready,
											mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.socket_mem_bus_if[0 + _mbase_mem_bus_if].rsp_valid,
											mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.socket_mem_bus_if[0 + _mbase_mem_bus_if].rsp_ready,
											mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.socket_mem_bus_if[0 + _mbase_mem_bus_if].req_data[624-:26]);
										dbg_sm_mon <= dbg_sm_mon + 1;
									end
								end'''
s = s.replace(anchor, mon, 1)

# --- L2 bypass external output monitor ---
anchor = "assign mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.l2cache.mem_bus_tmp_if[i + _mbase_bus_out_if].req_valid = req_valid_out[i];"
assert s.count(anchor) == 1
mon = anchor + '''
									integer dbg_l2b_mon = 0;
									always @(posedge clk) begin
										if (!reset && (dbg_l2b_mon < 80) &&
										    (mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.l2cache.mem_bus_tmp_if[i + _mbase_bus_out_if].req_valid ||
										     mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.l2cache.mem_bus_tmp_if[i + _mbase_bus_out_if].rsp_valid)) begin
											$display("L2B_OUT req_v=%b req_r=%b rsp_v=%b rsp_r=%b addr=%h",
												mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.l2cache.mem_bus_tmp_if[i + _mbase_bus_out_if].req_valid,
												mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.l2cache.mem_bus_tmp_if[i + _mbase_bus_out_if].req_ready,
												mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.l2cache.mem_bus_tmp_if[i + _mbase_bus_out_if].rsp_valid,
												mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.l2cache.mem_bus_tmp_if[i + _mbase_bus_out_if].rsp_ready,
												mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.l2cache.mem_bus_tmp_if[i + _mbase_bus_out_if].req_data[624-:26]);
											dbg_l2b_mon <= dbg_l2b_mon + 1;
										end
									end'''
s = s.replace(anchor, mon, 1)

p.write_text(s)
print('monitors v2 installed')
