from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()

anchor = '''\t// ALU last_tid / tmask trace
'''
assert s.count(anchor) == 1
mon = '''\t// GPR bank-1 (x1) write/read trace
\tinteger dbg_gpr1 = 0;
\talways @(posedge clk) begin
\t\tif (!reset && (dbg_gpr1 < 200)) begin
\t\t\tif (mini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.issue.g_slices[0].issue_slice.operands.g_collectors[0].g_gpr_rams[1].gpr_wr_enabled &&
\t\t\t    (mini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.issue.g_slices[0].issue_slice.operands.g_collectors[0].gpr_wr_addr == 5'd0)) begin
\t\t\t\t$display("GPRW1 bt=%h d=%h",
\t\t\t\t\tmini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.issue.g_slices[0].issue_slice.operands.g_collectors[0].gpr_wr_byteen,
\t\t\t\t\tmini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.issue.g_slices[0].issue_slice.operands.g_collectors[0].opc_writeback_if.data[129-:128]);
\t\t\t\tdbg_gpr1 <= dbg_gpr1 + 1;
\t\t\tend
\t\t\tif (mini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.issue.g_slices[0].issue_slice.operands.g_collectors[0].gpr_rd_valid_st2[1] &&
\t\t\t    (mini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.issue.g_slices[0].issue_slice.operands.g_collectors[0].g_gpr_rams[1].gpr_rd_addr == 5'd0)) begin
\t\t\t\t$display("GPRR1 d=%h",
\t\t\t\t\tmini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.issue.g_slices[0].issue_slice.operands.g_collectors[0].gpr_rd_data_st2[1]);
\t\t\t\tdbg_gpr1 <= dbg_gpr1 + 1;
\t\t\tend
\t\tend
\tend
''' + anchor
s = s.replace(anchor, mon, 1)
p.write_text(s)
print('GPR x1 write/read monitor installed')
