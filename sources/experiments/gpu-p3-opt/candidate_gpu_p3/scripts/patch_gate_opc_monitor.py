from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()

# Remove the failed GPR monitor block if present (up to the ALU anchor).
start = s.find('\t// GPR bank-1 (x1) write/read trace')
if start != -1:
    end = s.find('\t// ALU last_tid / tmask trace', start)
    assert end != -1
    s = s[:start] + s[end:]

anchor = '''\t// ALU last_tid / tmask trace
'''
assert s.count(anchor) == 1
mon = '''\t// opc writeback view for x1 (does the collector accept the write?)
\tinteger dbg_opc = 0;
\talways @(posedge clk) begin
\t\tif (!reset && (dbg_opc < 120) &&
\t\t    mini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.issue.g_slices[0].issue_slice.operands.g_collectors[0].opc_writeback_if.valid &&
\t\t    (mini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.issue.g_slices[0].issue_slice.operands.g_collectors[0].opc_writeback_if.data[151-:6] == 6'd1)) begin
\t\t\t$display("OPCWB wb=%b bt=%h d=%h",
\t\t\t\tmini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.issue.g_slices[0].issue_slice.operands.g_collectors[0].opc_writeback_if.data[154],
\t\t\t\tmini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.issue.g_slices[0].issue_slice.operands.g_collectors[0].opc_writeback_if.data[145-:16],
\t\t\t\tmini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.issue.g_slices[0].issue_slice.operands.g_collectors[0].opc_writeback_if.data[129-:128]);
\t\t\tdbg_opc <= dbg_opc + 1;
\t\tend
\tend
''' + anchor
s = s.replace(anchor, mon, 1)
p.write_text(s)
print('opc writeback x1 monitor installed')
