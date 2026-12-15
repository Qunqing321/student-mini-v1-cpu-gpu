from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()

old = '''\t// register writeback diagnostics: captures the JAL link value written to x1
\tinteger dbg_wb = 0;
\talways @(posedge clk) begin
\t\tif (!reset && writeback_if[0].valid && (dbg_wb < 160) &&
\t\t    (writeback_if[0].data[151-:6] == 6'd1)) begin
\t\t\t$display("WB ra pc=%h d=%h bt=%h eop=%b",
\t\t\t\twriteback_if[0].data[184-:30], writeback_if[0].data[129-:128],
\t\t\t\twriteback_if[0].data[145-:16], writeback_if[0].data[192]);
\t\t\tdbg_wb <= dbg_wb + 1;
\t\tend
\tend
'''
assert s.count(old) == 1
new = '''\t// register writeback diagnostics: captures the JAL link value written to x1
\tinteger dbg_wb = 0;
\talways @(posedge clk) begin
\t\tif (!reset && mini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.writeback_if[0].valid && (dbg_wb < 160) &&
\t\t    (mini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.writeback_if[0].data[151-:6] == 6'd1)) begin
\t\t\t$display("WB ra pc=%h d=%h bt=%h eop=%b",
\t\t\t\tmini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.writeback_if[0].data[184-:30],
\t\t\t\tmini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.writeback_if[0].data[129-:128],
\t\t\t\tmini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.writeback_if[0].data[145-:16],
\t\t\t\tmini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.writeback_if[0].data[192]);
\t\t\tdbg_wb <= dbg_wb + 1;
\t\tend
\tend
'''
s = s.replace(old, new, 1)
p.write_text(s)
print('writeback monitor path fixed')
