from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()

anchor = '''\t// scheduler tmask trace
'''
assert s.count(anchor) == 1
mon = '''\t// ALU last_tid / tmask trace
\tinteger dbg_alu = 0;
\talways @(posedge clk) begin
\t\tif (!reset && (dbg_alu < 160) &&
\t\t    mini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.execute.alu_unit.g_blocks[0].pe_execute_if[0].valid) begin
\t\t\t$display("ALUTID tm=%h last=%h",
\t\t\t\tmini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.execute.alu_unit.g_blocks[0].pe_execute_if[0].data[464-:4],
\t\t\t\tmini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.execute.alu_unit.g_blocks[0].last_tid);
\t\t\tdbg_alu <= dbg_alu + 1;
\t\tend
\tend
''' + anchor
s = s.replace(anchor, mon, 1)
p.write_text(s)
print('ALU last_tid monitor installed')
