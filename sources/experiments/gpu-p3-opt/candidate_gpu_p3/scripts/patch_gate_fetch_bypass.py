from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()

# 1) Top-level fetch port wires.
anchor = 'assign l3_perf = l3cache.cache_perf;'
assert s.count(anchor) == 1
wires = anchor + '''
	// gate replay fetch bypass: use the otherwise-unused top memory bank 0.
	wire fetch_req_valid;
	wire [25:0] fetch_req_addr;
	wire fetch_req_bank;
	wire fetch_req_pending;
	wire fetch_rsp_valid;
	wire [511:0] fetch_rsp_data;
'''
s = s.replace(anchor, wires, 1)

# 2) Replace the L3 g_mem_bus_if pin mapping with the fetch/L3 mux.
start = s.index('\t\t\tassign mem_req_valid[i] = mem_bus_if[i].req_valid;')
end = s.index('\t\t\tassign mem_rsp_ready[i] = mem_bus_if[i].rsp_ready;', start) + len('\t\t\tassign mem_rsp_ready[i] = mem_bus_if[i].rsp_ready;')
mux = '''			// fetch bypass on bank 0; L3 owns bank 1 in this generated proxy.
			assign mem_req_valid[0] = fetch_req_valid && (fetch_req_bank == 1'b0);
			assign mem_req_rw[0] = 1'b0;
			assign mem_req_byteen[0*64+:64] = 64'b0;
			assign mem_req_addr[0*26+:26] = fetch_req_addr;
			assign mem_req_data[0*512+:512] = 512'b0;
			assign mem_req_tag[0*10+:10] = 10'h3FF;
			assign mem_req_valid[(1 - i)] = (fetch_req_valid && (fetch_req_bank == 1'b1)) ? 1'b1 : mem_bus_if[i].req_valid;
			assign mem_req_rw[(1 - i)] = (fetch_req_valid && (fetch_req_bank == 1'b1)) ? 1'b0 : mem_bus_if[i].req_data[625];
			assign mem_req_byteen[(1 - i)*64+:64] = (fetch_req_valid && (fetch_req_bank == 1'b1)) ? 64'b0 : mem_bus_if[i].req_data[86-:64];
			assign mem_req_addr[(1 - i)*26+:26] = (fetch_req_valid && (fetch_req_bank == 1'b1)) ? fetch_req_addr : mem_bus_if[i].req_data[624-:26];
			assign mem_req_data[(1 - i)*512+:512] = (fetch_req_valid && (fetch_req_bank == 1'b1)) ? 512'b0 : mem_bus_if[i].req_data[598-:512];
			assign mem_req_tag[(1 - i)*10+:10] = (fetch_req_valid && (fetch_req_bank == 1'b1)) ? 10'h3FF : mem_bus_if[i].req_data[9-:_param_5B66C_TAG_WIDTH];
			assign mem_bus_if[i].req_ready = (fetch_req_valid || fetch_req_pending) ? 1'b0 : mem_req_ready[(1 - i)];
			assign mem_bus_if[i].rsp_valid = (fetch_req_pending && (fetch_req_bank == 1'b1)) ? 1'b0 : mem_rsp_valid[(1 - i)];
			assign mem_bus_if[i].rsp_data[521-:512] = mem_rsp_data[(1 - i)*512+:512];
			assign mem_bus_if[i].rsp_data[9-:_param_5B66C_TAG_WIDTH] = mem_rsp_tag[(1 - i)*10+:10];
			assign mem_rsp_ready[(1 - i)] = (fetch_req_pending && (fetch_req_bank == 1'b1)) ? 1'b1 : mem_bus_if[i].rsp_ready;
			assign mem_rsp_ready[0] = (fetch_req_pending && (fetch_req_bank == 1'b0)) ? 1'b1 : 1'b0;
			assign fetch_rsp_valid =
				(fetch_req_pending && (fetch_req_bank == 1'b0) && mem_rsp_valid[0] && (mem_rsp_tag[0*10+:10] == 10'h3FF)) ||
				(fetch_req_pending && (fetch_req_bank == 1'b1) && mem_rsp_valid[1] && (mem_rsp_tag[1*10+:10] == 10'h3FF));
			assign fetch_rsp_data = fetch_req_bank ? mem_rsp_data[1*512+:512] : mem_rsp_data[0*512+:512];'''
s = s[:start] + mux + s[end:]

# 3) Replace the fetch output mux with the bypass adapter outputs.
core = 'mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.g_cores[_gv_core_id_1].core'
repls = {
 f'assign {core}.schedule_if.ready = icache_req_ready;':
 f'assign {core}.schedule_if.ready = (f_state == 2\'d0) && !f_valid;',
 f'assign {core}.fetch_if.valid = {core}.fetch_icache_if[_mbase_icache_bus_if].rsp_valid;':
 f'assign {core}.fetch_if.valid = f_valid;',
 f'assign {core}.fetch_if.data[65-:4] = rsp_tmask;':
 f'assign {core}.fetch_if.data[65-:4] = f_tmask;',
 f'assign {core}.fetch_if.data[67-:1] = rsp_tag;':
 f'assign {core}.fetch_if.data[67-:1] = f_wid;',
 f'assign {core}.fetch_if.data[66-:1] = rsp_cta_id;':
 f'assign {core}.fetch_if.data[66-:1] = f_cta;',
 f'assign {core}.fetch_if.data[61-:30] = rsp_PC;':
 f'assign {core}.fetch_if.data[61-:30] = f_pc;',
 f'assign {core}.fetch_if.data[31-:32] = {core}.fetch_icache_if[_mbase_icache_bus_if].rsp_data[33-:32];':
 f'assign {core}.fetch_if.data[31-:32] = f_instr;',
 f'assign {core}.fetch_if.data[68-:1] = rsp_uuid;':
 f'assign {core}.fetch_if.data[68-:1] = f_uuid;',
}
for a, b in repls.items():
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b, 1)

# 4) Add the fetch-bypass state machine inside the fetch block.
anchor = 'assign fetch_perf[43-:44] = perf_fetch_stalls;'
assert s.count(anchor) == 1
adapter = anchor + '''
									// gate replay fetch bypass: read the kernel directly from top bank 0/1.
									reg [1:0] f_state;
									reg f_valid, f_req_valid, f_pending, f_line_valid;
									reg [29:0] f_pc;
									reg [3:0] f_tmask;
									reg [0:0] f_wid, f_cta, f_uuid;
									reg [511:0] f_line;
									reg [25:0] f_line_addr;
									reg [31:0] f_instr;
									reg f_bank;
									wire f_req_ready = f_bank ? mini_physical_Vortex.mem_req_ready[1] : mini_physical_Vortex.mem_req_ready[0];
									assign mini_physical_Vortex.fetch_req_valid = f_req_valid;
									assign mini_physical_Vortex.fetch_req_addr = {1'b0, f_pc[29:5]};
									assign mini_physical_Vortex.fetch_req_bank = f_bank;
									assign mini_physical_Vortex.fetch_req_pending = f_pending;
									always @(posedge clk) begin
										if (reset) begin
											f_state <= 2'd0; f_valid <= 1'b0; f_req_valid <= 1'b0; f_pending <= 1'b0;
											f_line_valid <= 1'b0; f_instr <= 32'b0; f_pc <= 30'b0; f_tmask <= 4'b0;
											f_wid <= 1'b0; f_cta <= 1'b0; f_uuid <= 1'b0; f_bank <= 1'b0;
										end else begin
											if (f_valid && CORE.fetch_if.ready) f_valid <= 1'b0;
											case (f_state)
												2'd0: if (CORE.schedule_if.valid && !f_valid) begin
													f_pc <= CORE.schedule_if.data[29-:30];
													f_tmask <= CORE.schedule_if.data[33-:4];
													f_wid <= CORE.schedule_if.data[35-:1];
													f_cta <= CORE.schedule_if.data[34-:1];
													f_uuid <= CORE.schedule_if.data[36-:1];
													f_bank <= CORE.schedule_if.data[4];
													if (f_line_valid && (f_line_addr == CORE.schedule_if.data[29-:4])) begin
														f_instr <= f_line[CORE.schedule_if.data[3:0]*32+:32];
														f_valid <= 1'b1;
													end else begin
														f_req_valid <= 1'b1;
														f_pending <= 1'b1;
														f_state <= 2'd1;
													end
												end
												2'd1: if (f_req_ready) begin
													f_req_valid <= 1'b0;
													f_state <= 2'd2;
												end
												2'd2: if (mini_physical_Vortex.fetch_rsp_valid) begin
													f_line <= mini_physical_Vortex.fetch_rsp_data;
													f_line_addr <= f_pc[29:4];
													f_line_valid <= 1'b1;
													f_instr <= mini_physical_Vortex.fetch_rsp_data[f_pc[3:0]*32+:32];
													f_valid <= 1'b1;
													f_pending <= 1'b0;
													f_state <= 2'd0;
												end
											endcase
										end
									end
'''.replace('CORE', core)
s = s.replace(anchor, adapter, 1)

p.write_text(s)
print('fetch bypass installed')
