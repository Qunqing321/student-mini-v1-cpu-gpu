from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()

anchor = '''\t// ALU last_tid / tmask trace
'''
assert s.count(anchor) == 1
mon = '''\t// scoreboard rs1 trace at the collector
\tinteger dbg_sb = 0;
\talways @(posedge clk) begin
\t\tif (!reset && (dbg_sb < 80) &&
\t\t    mini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.issue.g_slices[0].issue_slice.operands.g_collectors[0].opc_scoreboard_if.valid &&
\t\t    (mini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.issue.g_slices[0].issue_slice.operands.g_collectors[0].opc_scoreboard_if.data[17-:6] == 6'd1)) begin
\t\t\t$display("SB rs1=%h rs2=%h rs3=%h used=%h",
\t\t\t\tmini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.issue.g_slices[0].issue_slice.operands.g_collectors[0].opc_scoreboard_if.data[17-:6],
\t\t\t\tmini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.issue.g_slices[0].issue_slice.operands.g_collectors[0].opc_scoreboard_if.data[11-:6],
\t\t\t\tmini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.issue.g_slices[0].issue_slice.operands.g_collectors[0].opc_scoreboard_if.data[5-:6],
\t\t\t\tmini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.issue.g_slices[0].issue_slice.operands.g_collectors[0].opc_scoreboard_if.data[30-:3]);
\t\t\tdbg_sb <= dbg_sb + 1;
\t\tend
\tend
''' + anchor
s = s.replace(anchor, mon, 1)
p.write_text(s)
print('scoreboard rs1 trace installed')
