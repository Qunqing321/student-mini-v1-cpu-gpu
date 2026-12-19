from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()

# 1) Fetch line address: f_pc is the 30-bit word address; a 64-byte line
#    is 16 words, so the 26-bit line address is f_pc[29:4], not f_pc[29:5].
old = 'assign mini_physical_Vortex.fetch_req_addr = {1\'b0, f_pc[29:5]};'
assert s.count(old) == 1, s.count(old)
s = s.replace(old, 'assign mini_physical_Vortex.fetch_req_addr = f_pc[29:4];', 1)

# 2) Fetch always uses bank 0 (bank 1 remains the L3's first memory port).
old = 'f_bank <= mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.g_cores[_gv_core_id_1].core.schedule_if.data[4];'
assert s.count(old) == 1, s.count(old)
s = s.replace(old, 'f_bank <= 1\'b0;', 1)

# 3) Replace the multi-driven fetch/L3 generate block with explicit,
#    single-driver banks: bank 1 = L3 port 0, bank 0 = fetch (priority) muxed
#    with L3 port 1.  Responses are routed back by the 0x3FF fetch tag.
start_marker = '\tgenvar _gv_i_1;\n\tgenerate\n\t\tfor (_gv_i_1 = 0; _gv_i_1 < VX_gpu_pkg_L3_MEM_PORTS; _gv_i_1 = _gv_i_1 + 1) begin : g_mem_bus_if\n'
assert s.count(start_marker) == 1, s.count(start_marker)
start = s.index(start_marker)
end_marker = '\t\tend\n\tendgenerate\n'
# find the first end/endgenerate pair after start
end = s.index(end_marker, start) + len(end_marker)

new_block = '''\t// gate replay fetch bypass: bank 1 is the L3's first memory port; bank 0
\t// is shared between the L3's second port and the instruction fetch, with
\t// fetch priority.  All drivers are explicit to avoid multi-driven nets.
\tassign mem_req_valid[1] = mem_bus_if[0].req_valid;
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

\tassign mem_req_valid[0] = fetch_req_valid ? 1'b1 : mem_bus_if[1].req_valid;
\tassign mem_req_rw[0] = fetch_req_valid ? 1'b0 : mem_bus_if[1].req_data[625];
\tassign mem_req_byteen[0*64+:64] = fetch_req_valid ? 64'b0 : mem_bus_if[1].req_data[86-:64];
\tassign mem_req_addr[0*26+:26] = fetch_req_valid ? fetch_req_addr : mem_bus_if[1].req_data[624-:26];
\tassign mem_req_data[0*512+:512] = fetch_req_valid ? 512'b0 : mem_bus_if[1].req_data[598-:512];
\tassign mem_req_tag[0*10+:10] = fetch_req_valid ? 10'h3FF : mem_bus_if[1].req_data[9-:_param_5B66C_TAG_WIDTH];
\tassign mem_bus_if[1].req_ready = fetch_req_valid ? 1'b0 : mem_req_ready[0];
\tassign mem_bus_if[1].rsp_valid = (mem_rsp_valid[0] && (mem_rsp_tag[0*10+:10] == 10'h3FF)) ? 1'b0 : mem_rsp_valid[0];
\tassign mem_bus_if[1].rsp_data[521-:512] = mem_rsp_data[0*512+:512];
\tassign mem_bus_if[1].rsp_data[9-:_param_5B66C_TAG_WIDTH] = mem_rsp_tag[0*10+:10];
\tassign mem_rsp_ready[0] = (mem_rsp_valid[0] && (mem_rsp_tag[0*10+:10] == 10'h3FF)) ? 1'b1 : mem_bus_if[1].rsp_ready;
\tassign fetch_rsp_valid = fetch_req_pending && mem_rsp_valid[0] && (mem_rsp_tag[0*10+:10] == 10'h3FF);
\tassign fetch_rsp_data = mem_rsp_data[0*512+:512];
'''
s = s[:start] + new_block + s[end:]

p.write_text(s)
print('fetch address + single-driver bank0 mux installed')
