from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()

# 1) Module-scope wires for the direct coalescer word-memory path.
old = '''\twire dc_direct_req_valid;
\twire [625:0] dc_direct_req_data;
\twire dc_direct_req_ready;
\twire dc_direct_rsp_valid;
\twire [521:0] dc_direct_rsp_data;
\twire dc_direct_rsp_ready;
'''
assert s.count(old) == 1, s.count(old)
new = '''\twire dc_direct_req_valid;
\twire [625:0] dc_direct_req_data;
\twire dc_direct_req_ready;
\twire dc_direct_rsp_valid;
\twire [521:0] dc_direct_rsp_data;
\twire dc_direct_rsp_ready;
\t// gate replay word-level data bypass (DCache coalescer output).
\twire dcw_req_valid;
\twire [1:0] dcw_req_mask;
\twire dcw_req_rw;
\twire [15:0] dcw_req_byteen;
\twire [57:0] dcw_req_addr;
\twire [25:0] dcw_req_user;
\twire [127:0] dcw_req_data;
\twire [3:0] dcw_req_tag;
\twire dcw_req_ready;
\twire dcw_rsp_valid;
\twire [1:0] dcw_rsp_mask;
\twire [127:0] dcw_rsp_data;
\twire [3:0] dcw_rsp_tag;
\twire dcw_rsp_ready;
\treg [1:0] dcw_state;
\treg [1:0] dcw_mask_q;
\treg dcw_rw_q;
\treg [15:0] dcw_byteen_q;
\treg [57:0] dcw_addr_q;
\treg [127:0] dcw_data_q;
\treg [3:0] dcw_tag_q;
\treg [511:0] dcw_line_q;
\treg [511:0] dcw_wdata;
\treg [63:0] dcw_wbyteen;
'''
s = s.replace(old, new, 1)

# 2) Rewire the coalescer output ports to the direct word adapter.
old_ports = '''\t\t\t\t\t\t\t\t\t\t\t\t.out_req_valid(dcache_coalesced_if[i].req_valid),
\t\t\t\t\t\t\t\t\t\t\t\t.out_req_mask(dcache_coalesced_if[i].req_data[234-:2]),
\t\t\t\t\t\t\t\t\t\t\t\t.out_req_rw(dcache_coalesced_if[i].req_data[232]),
\t\t\t\t\t\t\t\t\t\t\t\t.out_req_byteen(dcache_coalesced_if[i].req_data[45-:16]),
\t\t\t\t\t\t\t\t\t\t\t\t.out_req_addr(dcache_coalesced_if[i].req_data[231-:58]),
\t\t\t\t\t\t\t\t\t\t\t\t.out_req_user(dcache_coalesced_if[i].req_data[29-:26]),
\t\t\t\t\t\t\t\t\t\t\t\t.out_req_data(dcache_coalesced_if[i].req_data[173-:128]),
\t\t\t\t\t\t\t\t\t\t\t\t.out_req_tag(dcache_coalesced_if[i].req_data[3-:4]),
\t\t\t\t\t\t\t\t\t\t\t\t.out_req_ready(dcache_coalesced_if[i].req_ready),
\t\t\t\t\t\t\t\t\t\t\t\t.out_rsp_valid(dcache_coalesced_if[i].rsp_valid),
\t\t\t\t\t\t\t\t\t\t\t\t.out_rsp_mask(dcache_coalesced_if[i].rsp_data[133-:2]),
\t\t\t\t\t\t\t\t\t\t\t\t.out_rsp_data(dcache_coalesced_if[i].rsp_data[131-:128]),
\t\t\t\t\t\t\t\t\t\t\t\t.out_rsp_tag(dcache_coalesced_if[i].rsp_data[3-:4]),
\t\t\t\t\t\t\t\t\t\t\t\t.out_rsp_ready(dcache_coalesced_if[i].rsp_ready)
'''
assert s.count(old_ports) == 1, s.count(old_ports)
new_ports = '''\t\t\t\t\t\t\t\t\t\t\t\t.out_req_valid(dcw_req_valid),
\t\t\t\t\t\t\t\t\t\t\t\t.out_req_mask(dcw_req_mask),
\t\t\t\t\t\t\t\t\t\t\t\t.out_req_rw(dcw_req_rw),
\t\t\t\t\t\t\t\t\t\t\t\t.out_req_byteen(dcw_req_byteen),
\t\t\t\t\t\t\t\t\t\t\t\t.out_req_addr(dcw_req_addr),
\t\t\t\t\t\t\t\t\t\t\t\t.out_req_user(dcw_req_user),
\t\t\t\t\t\t\t\t\t\t\t\t.out_req_data(dcw_req_data),
\t\t\t\t\t\t\t\t\t\t\t\t.out_req_tag(dcw_req_tag),
\t\t\t\t\t\t\t\t\t\t\t\t.out_req_ready(dcw_req_ready),
\t\t\t\t\t\t\t\t\t\t\t\t.out_rsp_valid(dcw_rsp_valid),
\t\t\t\t\t\t\t\t\t\t\t\t.out_rsp_mask(dcw_rsp_mask),
\t\t\t\t\t\t\t\t\t\t\t\t.out_rsp_data(dcw_rsp_data),
\t\t\t\t\t\t\t\t\t\t\t\t.out_rsp_tag(dcw_rsp_tag),
\t\t\t\t\t\t\t\t\t\t\t\t.out_rsp_ready(dcw_rsp_ready)
'''
s = s.replace(old_ports, new_ports, 1)

# 3) Tie off the now-unused DCache adapter input side.
anchor = '''\t\t\t\t\t\t\t\t\t\t\t\t.out_rsp_ready(dcw_rsp_ready)
\t\t\t\t\t\t\t\t\t\t\t);
\t\t\t\t\t\t\t\t\t\tend
\t\t\t\t\t\t\t\t\tend
'''
assert s.count(anchor) == 1, s.count(anchor)
tieoff = '''\t\t\t\t\t\t\t\t\t\t\t\t.out_rsp_ready(dcw_rsp_ready)
\t\t\t\t\t\t\t\t\t\t\t);
\t\t\t\t\t\t\t\t\t\t\tassign dcache_coalesced_if[i].req_valid = 1'b0;
\t\t\t\t\t\t\t\t\t\t\tassign dcache_coalesced_if[i].req_data = '0;
\t\t\t\t\t\t\t\t\t\t\tassign dcache_coalesced_if[i].rsp_ready = 1'b0;
\t\t\t\t\t\t\t\t\t\tend
\t\t\t\t\t\t\t\t\tend
'''
s = s.replace(anchor, tieoff, 1)

# 4) Bank 1 is now driven by the uncached word adapter; the DCache line
#    interface stays idle (served with ready=1 and no response).
old_top = '''\tassign mem_req_valid[1] = dc_direct_req_valid;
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
'''
assert s.count(old_top) == 1, s.count(old_top)
new_top = '''\tassign mem_req_valid[1] = (dcw_state == 2'd1);
\tassign mem_req_rw[1] = dcw_rw_q;
\tassign mem_req_byteen[1*64+:64] = dcw_wbyteen;
\tassign mem_req_addr[1*26+:26] = dcw_addr_q[28:3];
\tassign mem_req_data[1*512+:512] = dcw_wdata;
\tassign mem_req_tag[1*10+:10] = 10'h3FE;
\tassign mem_rsp_ready[1] = (dcw_state == 2'd3) && mem_rsp_valid[1] && (mem_rsp_tag[1*10+:10] == 10'h3FE);
\t// The DCache line port is unused: accept and drop any residual requests.
\tassign dc_direct_req_ready = 1'b1;
\tassign dc_direct_rsp_valid = 1'b0;
\tassign dc_direct_rsp_data = '0;
'''
s = s.replace(old_top, new_top, 1)

# 5) Add the uncached 2x64-bit word-memory adapter (one request at a time).
anchor2 = '''\t// Trace: /mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-boundary/79a313736ae169f5f5def856c037d6ac7476a0dec4a9e2eec5be1ddc612bd875/mini_Vortex/src/Vortex.sv:111:5
\twire [0:0] per_cluster_busy;
'''
assert s.count(anchor2) == 1, s.count(anchor2)
adapter = '''\t// Uncached line-backed 2x64-bit word adapter for the global LSU path.
\tassign dcw_req_ready = (dcw_state == 2'd0);
\tassign dcw_rsp_valid = (dcw_state == 2'd2);
\tassign dcw_rsp_mask = dcw_mask_q;
\tassign dcw_rsp_tag = dcw_tag_q;
\tassign dcw_rsp_data = dcw_rw_q ? dcw_data_q : {dcw_line_q[{dcw_addr_q[31:29], 6'b0} +: 64], dcw_line_q[{dcw_addr_q[2:0], 6'b0} +: 64]};
\talways @* begin
\t\tdcw_wdata = 512'b0;
\t\tdcw_wbyteen = 64'b0;
\t\tif (dcw_rw_q) begin
\t\t\tif (dcw_mask_q[0]) begin
\t\t\t\tdcw_wdata = ({448'b0, dcw_data_q[63:0]} << {dcw_addr_q[2:0], 6'b0});
\t\t\t\tdcw_wbyteen = ({56'b0, dcw_byteen_q[7:0]} << {dcw_addr_q[2:0], 3'b0});
\t\t\tend
\t\t\tif (dcw_mask_q[1]) begin
\t\t\t\tdcw_wdata = dcw_wdata | ({448'b0, dcw_data_q[127:64]} << {dcw_addr_q[31:29], 6'b0});
\t\t\t\tdcw_wbyteen = dcw_wbyteen | ({56'b0, dcw_byteen_q[15:8]} << {dcw_addr_q[31:29], 3'b0});
\t\t\tend
\t\tend
\tend
\talways @(posedge clk) begin
\t\tif (reset) begin
\t\t\tdcw_state <= 2'd0;
\t\t\tdcw_mask_q <= 2'b0; dcw_rw_q <= 1'b0; dcw_byteen_q <= 16'b0;
\t\t\tdcw_addr_q <= 58'b0; dcw_data_q <= 128'b0; dcw_tag_q <= 4'b0; dcw_line_q <= 512'b0;
\t\tend else begin
\t\t\tcase (dcw_state)
\t\t\t\t2'd0: if (dcw_req_valid) begin
\t\t\t\t\tdcw_mask_q <= dcw_req_mask;
\t\t\t\t\tdcw_rw_q <= dcw_req_rw;
\t\t\t\t\tdcw_byteen_q <= dcw_req_byteen;
\t\t\t\t\tdcw_addr_q <= dcw_req_addr;
\t\t\t\t\tdcw_data_q <= dcw_req_data;
\t\t\t\t\tdcw_tag_q <= dcw_req_tag;
\t\t\t\t\tdcw_state <= 2'd1;
\t\t\t\tend
\t\t\t\t2'd1: if (mem_req_ready[1]) dcw_state <= dcw_rw_q ? 2'd2 : 2'd3;
\t\t\t\t2'd3: if (mem_rsp_valid[1] && (mem_rsp_tag[1*10+:10] == 10'h3FE)) begin
\t\t\t\t\tdcw_line_q <= mem_rsp_data[1*512+:512];
\t\t\t\t\tdcw_state <= 2'd2;
\t\t\t\tend
\t\t\t\t2'd2: if (dcw_rsp_ready) dcw_state <= 2'd0;
\t\t\tendcase
\t\tend
\tend
''' + anchor2
s = s.replace(anchor2, adapter, 1)

p.write_text(s)
print('uncached coalescer word-memory adapter installed')
