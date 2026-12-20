from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()

# 0) Module-scope wires for the direct DCache line-memory path.
old = '''\twire fetch_req_valid;
\twire [25:0] fetch_req_addr;
\twire fetch_req_bank;
\twire fetch_req_pending;
\twire fetch_rsp_valid;
\twire [511:0] fetch_rsp_data;
'''
assert s.count(old) == 1, s.count(old)
new = '''\twire fetch_req_valid;
\twire [25:0] fetch_req_addr;
\twire fetch_req_bank;
\twire fetch_req_pending;
\twire fetch_rsp_valid;
\twire [511:0] fetch_rsp_data;
\t// gate replay data bypass: the DCache's line memory port is served
\t// directly by the top-level memory instead of the broken L2/L3 path.
\twire dc_direct_req_valid;
\twire [625:0] dc_direct_req_data;
\twire dc_direct_req_ready;
\twire dc_direct_rsp_valid;
\twire [521:0] dc_direct_rsp_data;
\twire dc_direct_rsp_ready;
'''
s = s.replace(old, new, 1)

# 1) At the socket DCache memory port, disconnect the L2/L3 connection and
#    route the DCache line request/response to the direct wires.
repls = [
("assign mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.dcache_mem_bus_if[i + _mbase_mem_bus_if].req_valid = mem_bus_tmp_if[0].req_valid;",
 "assign dc_direct_req_valid = mem_bus_tmp_if[0].req_valid;\n\t\t\t\t\t\t\tassign mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.dcache_mem_bus_if[i + _mbase_mem_bus_if].req_valid = 1'b0;"),
("assign mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.dcache_mem_bus_if[i + _mbase_mem_bus_if].req_data = mem_bus_tmp_if[0].req_data;",
 "assign dc_direct_req_data = mem_bus_tmp_if[0].req_data;\n\t\t\t\t\t\t\tassign mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.dcache_mem_bus_if[i + _mbase_mem_bus_if].req_data = '0;"),
("assign mem_bus_tmp_if[0].req_ready = mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.dcache_mem_bus_if[i + _mbase_mem_bus_if].req_ready;",
 "assign mem_bus_tmp_if[0].req_ready = dc_direct_req_ready;"),
("assign mem_bus_tmp_if[0].rsp_valid = mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.dcache_mem_bus_if[i + _mbase_mem_bus_if].rsp_valid;",
 "assign mem_bus_tmp_if[0].rsp_valid = dc_direct_rsp_valid;"),
("assign mem_bus_tmp_if[0].rsp_data = mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.dcache_mem_bus_if[i + _mbase_mem_bus_if].rsp_data;",
 "assign mem_bus_tmp_if[0].rsp_data = dc_direct_rsp_data;"),
("assign mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.dcache_mem_bus_if[i + _mbase_mem_bus_if].rsp_ready = mem_bus_tmp_if[0].rsp_ready;",
 "assign dc_direct_rsp_ready = mem_bus_tmp_if[0].rsp_ready;\n\t\t\t\t\t\t\tassign mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.dcache_mem_bus_if[i + _mbase_mem_bus_if].rsp_ready = 1'b0;"),
]
# The g_we block is followed by an else g_ro block using the same first two
# lines; replace only the first (g_we) occurrence of each.
for oldl, newl in repls:
    assert s.count(oldl) >= 1, oldl[:80]
    s = s.replace(oldl, newl, 1)

# 2) Bank 1 is now the direct DCache line port; the L3 is fully disconnected.
old_top = '''\tassign mem_req_valid[1] = mem_bus_if[0].req_valid;
\tassign mem_req_rw[1] = mem_bus_if[0].req_data[625];
\tassign mem_req_byteen[1*64+:64] = mem_bus_if[0].req_data[86-:64];
\tassign mem_req_addr[1*26+:26] = mem_bus_if[0].req_data[624-:26];
\tassign mem_req_data[1*512+:512] = mem_bus_if[0].req_data[598-:512];
\tassign mem_req_tag[1*10+:10] = mem_bus_if[0].req_data[9-:_param_5B66C_TAG_WIDTH];
\tassign mem_bus_if[0].req_ready = mem_req_ready[1];
\tassign mem_bus_if[0].rsp_valid = mem_rsp_valid[1];
\tassign mem_bus_if[0].rsp_data[521-:512] = mem_rsp_data[1*512+:512];
\tassign mem_bus_if[0].rsp_data[9-:_param_5B66C_TAG_WIDTH] = mem_rsp_tag[1*10+:10];
\tassign mem_rsp_ready[1] = mem_bus_if[0].rsp_ready;
'''
assert s.count(old_top) == 1, s.count(old_top)
new_top = '''\tassign mem_req_valid[1] = dc_direct_req_valid;
\tassign mem_req_rw[1] = dc_direct_req_data[625];
\tassign mem_req_byteen[1*64+:64] = dc_direct_req_data[86-:64];
\tassign mem_req_addr[1*26+:26] = dc_direct_req_data[624-:26];
\tassign mem_req_data[1*512+:512] = dc_direct_req_data[598-:512];
\tassign mem_req_tag[1*10+:10] = dc_direct_req_data[9-:_param_5B66C_TAG_WIDTH];
\tassign dc_direct_req_ready = mem_req_ready[1];
\tassign dc_direct_rsp_valid = mem_rsp_valid[1];
\tassign dc_direct_rsp_data[521-:512] = mem_rsp_data[1*512+:512];
\tassign dc_direct_rsp_data[9-:_param_5B66C_TAG_WIDTH] = mem_rsp_tag[1*10+:10];
\tassign mem_rsp_ready[1] = dc_direct_rsp_ready;
\t// The L3/L2 path is unused in this replay: tie its memory ports off.
\tassign mem_bus_if[0].req_ready = 1'b0;
\tassign mem_bus_if[0].rsp_valid = 1'b0;
\tassign mem_bus_if[0].rsp_data[521-:512] = 512'b0;
\tassign mem_bus_if[0].rsp_data[9-:_param_5B66C_TAG_WIDTH] = 10'b0;
'''
s = s.replace(old_top, new_top, 1)

p.write_text(s)
print('direct DCache line-memory bypass installed on top port 1')
