from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()

# 1) Bank 0 is dedicated to the instruction fetch.  The L3's second memory
#    port is left unconnected (the L3 path is bypassed for data separately).
old = '''\tassign mem_req_valid[0] = fetch_req_valid ? 1'b1 : mem_bus_if[1].req_valid;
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
assert s.count(old) == 1, s.count(old)
new = '''\tassign mem_req_valid[0] = fetch_req_valid;
\tassign mem_req_rw[0] = 1'b0;
\tassign mem_req_byteen[0*64+:64] = 64'b0;
\tassign mem_req_addr[0*26+:26] = fetch_req_addr;
\tassign mem_req_data[0*512+:512] = 512'b0;
\tassign mem_req_tag[0*10+:10] = 10'h3FF;
\tassign mem_bus_if[1].req_ready = 1'b0;
\tassign mem_bus_if[1].rsp_valid = 1'b0;
\tassign mem_bus_if[1].rsp_data[521-:512] = 512'b0;
\tassign mem_bus_if[1].rsp_data[9-:_param_5B66C_TAG_WIDTH] = 10'b0;
\tassign mem_rsp_ready[0] = 1'b1;
\tassign fetch_rsp_valid = fetch_req_pending && mem_rsp_valid[0];
\tassign fetch_rsp_data = mem_rsp_data[0*512+:512]; // bank 0 is fetch-only: every response is ours
'''
s = s.replace(old, new, 1)

# 2) The generated ICache is no longer used: the fetch bypass reads memory
#    directly.  Stop it from injecting requests into the L2/L3 path.
old2 = 'assign icache_req_valid = mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.g_cores[_gv_core_id_1].core.schedule_if.valid;'
assert s.count(old2) == 1, s.count(old2)
s = s.replace(old2, 'assign icache_req_valid = 1\'b0; // fetch bypass: generated ICache unused', 1)

# 3) Replace the capped per-cycle FDBG monitor with an event monitor so long
#    runs stay readable and the fetch response/completion is not hidden.
old3 = '''\t\t\t\t\t\t\t\t\tinteger dbg_fb = 0;
\t\t\t\t\t\t\t\t\talways @(posedge clk) begin
\t\t\t\t\t\t\t\t\t\tif (!reset && (dbg_fb < 120) &&
\t\t\t\t\t\t\t\t\t\t    (f_req_valid || f_pending || f_valid || mini_physical_Vortex.fetch_rsp_valid)) begin
\t\t\t\t\t\t\t\t\t\t\t$display("FDBG st=%d req=%b pend=%b bank=%b pc=%h addr=%h instr=%h rspv=%b rspd=%h rtag=%h",
\t\t\t\t\t\t\t\t\t\t\t\tf_state, f_req_valid, f_pending, f_bank, f_pc,
\t\t\t\t\t\t\t\t\t\t\t\tmini_physical_Vortex.fetch_req_addr, f_instr,
\t\t\t\t\t\t\t\t\t\t\t\tmini_physical_Vortex.fetch_rsp_valid,
\t\t\t\t\t\t\t\t\t\t\t\tmini_physical_Vortex.fetch_rsp_data[31:0],
\t\t\t\t\t\t\t\t\t\t\t\tmini_physical_Vortex.mem_rsp_tag[0*10+:10]);
\t\t\t\t\t\t\t\t\t\t\tdbg_fb <= dbg_fb + 1;
\t\t\t\t\t\t\t\t\t\tend
\t\t\t\t\t\t\t\t\tend
'''
assert s.count(old3) == 1, s.count(old3)
new3 = '''\t\t\t\t\t\t\t\t\tinteger dbg_fb = 0;
\t\t\t\t\t\t\t\t\treg [1:0] dbg_fstate_d = 0;
\t\t\t\t\t\t\t\t\treg dbg_fvalid_d = 0;
\t\t\t\t\t\t\t\t\talways @(posedge clk) begin
\t\t\t\t\t\t\t\t\t\tdbg_fstate_d <= f_state;
\t\t\t\t\t\t\t\t\t\tdbg_fvalid_d <= f_valid;
\t\t\t\t\t\t\t\t\t\tif (!reset &&
\t\t\t\t\t\t\t\t\t\t    ((f_state != dbg_fstate_d) || mini_physical_Vortex.fetch_rsp_valid || f_req_valid)) begin
\t\t\t\t\t\t\t\t\t\t\t$display("FDBG st=%d req=%b pend=%b pc=%h addr=%h instr=%h rspv=%b rspd=%h",
\t\t\t\t\t\t\t\t\t\t\t\tf_state, f_req_valid, f_pending, f_pc,
\t\t\t\t\t\t\t\t\t\t\t\tmini_physical_Vortex.fetch_req_addr, f_instr,
\t\t\t\t\t\t\t\t\t\t\t\tmini_physical_Vortex.fetch_rsp_valid,
\t\t\t\t\t\t\t\t\t\t\t\tmini_physical_Vortex.fetch_rsp_data[31:0]);
\t\t\t\t\t\t\t\t\t\t\tdbg_fb <= dbg_fb + 1;
\t\t\t\t\t\t\t\t\t\tend
\t\t\t\t\t\t\t\t\t\tif (!reset && f_valid && !dbg_fvalid_d) begin
\t\t\t\t\t\t\t\t\t\t\t$display("FVALID pc=%h instr=%h wid=%b", f_pc, f_instr, f_wid);
\t\t\t\t\t\t\t\t\t\tend
\t\t\t\t\t\t\t\t\tend
'''
s = s.replace(old3, new3, 1)

p.write_text(s)
print('bank0 fetch-only + ICache off + event monitor installed')
