from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()

marker = '.rdata(gpr_rd_data_st2[32 * (b * 4)+:128])'
pos = s.find(marker)
assert pos != -1
end = s.find(');', pos)
assert end != -1
end += 2  # include );

mon = '''
\t\t\t\t\t\t\t\t\t\t\t\t\t\tinteger dbg_gpr_ram = 0;
\t\t\t\t\t\t\t\t\t\t\t\t\t\talways @(posedge clk) begin
\t\t\t\t\t\t\t\t\t\t\t\t\t\t\tif (!reset && (dbg_gpr_ram < 240)) begin
\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\tif (gpr_wr_enabled && (gpr_wr_addr == 5'd0) && (|gpr_wr_byteen[3:0])) begin
\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t$display("GPRW b=%0d bt=%h d=%h", b, gpr_wr_byteen,
\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\tmini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.g_cores[_gv_core_id_1].core.issue.g_slices[_gv_issue_id_1].issue_slice.operands.g_collectors[_gv_i_237].opc_writeback_if.data[129-:128]);
\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\tdbg_gpr_ram <= dbg_gpr_ram + 1;
\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\tend
\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\tif (pipe_fire_st1 && gpr_rd_valid_st1[b] && (gpr_rd_addr == 5'd0)) begin
\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t$display("GPRR b=%0d d=%h", b, gpr_rd_data_st2[32 * (b * 4)+:128]);
\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\tdbg_gpr_ram <= dbg_gpr_ram + 1;
\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\tend
\t\t\t\t\t\t\t\t\t\t\t\t\t\t\tend
\t\t\t\t\t\t\t\t\t\t\t\t\t\tend
'''
s = s[:end] + mon + s[end:]
p.write_text(s)
print('GPR RAM write/read monitor inserted')
