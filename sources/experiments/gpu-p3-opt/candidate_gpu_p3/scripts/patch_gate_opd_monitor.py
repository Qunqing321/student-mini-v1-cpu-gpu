from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()

anchor = '''\t// ALU last_tid / tmask trace
'''
assert s.count(anchor) == 1
mon = '''\t// operand-collector bank/slot trace
\tinteger dbg_opd = 0;
\talways @(posedge clk) begin
\t\tif (!reset && (dbg_opd < 200) && (|mini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.issue.g_slices[0].issue_slice.operands.g_collectors[0].gpr_rd_valid_st2)) begin
\t\t\t$display("OPD opd=%h bnk=%h reg=%h v=%h",
\t\t\t\tmini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.issue.g_slices[0].issue_slice.operands.g_collectors[0].gpr_rd_opd_st2,
\t\t\t\tmini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.issue.g_slices[0].issue_slice.operands.g_collectors[0].req_bank_idx,
\t\t\t\tmini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.issue.g_slices[0].issue_slice.operands.g_collectors[0].gpr_rd_reg_st1,
\t\t\t\tmini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.issue.g_slices[0].issue_slice.operands.g_collectors[0].gpr_rd_valid_st2);
\t\t\tdbg_opd <= dbg_opd + 1;
\t\tend
\tend
''' + anchor
s = s.replace(anchor, mon, 1)
p.write_text(s)
print('operand-collector trace installed')
