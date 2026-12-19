from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()

anchor = '''\t// data bypass diagnostics
\tinteger dbg_dcw = 0;
'''
assert s.count(anchor) == 1
mon = '''\t// scheduler tmask trace
\treg [3:0] dbg_tmask_d = 4'h0;
\tinteger dbg_tmask_n = 0;
\talways @(posedge clk) begin
\t\tif (!reset && mini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.schedule_if.valid && (dbg_tmask_n < 200)) begin
\t\t\tif (mini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.schedule_if.data[33-:4] != dbg_tmask_d) begin
\t\t\t\t$display("TMASK %h -> %h pc=%h",
\t\t\t\t\tdbg_tmask_d,
\t\t\t\t\tmini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.schedule_if.data[33-:4],
\t\t\t\t\tmini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.schedule_if.data[29-:30]);
\t\t\t\tdbg_tmask_d <= mini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.schedule_if.data[33-:4];
\t\t\t\tdbg_tmask_n <= dbg_tmask_n + 1;
\t\t\tend
\t\tend
\tend
''' + anchor
s = s.replace(anchor, mon, 1)
p.write_text(s)
print('tmask trace installed')
