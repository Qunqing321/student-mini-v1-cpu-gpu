from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()

old = '''\t\tif (!reset && (dbg_alu < 160) &&
\t\t    mini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.execute.alu_unit.g_blocks[0].pe_execute_if[0].valid) begin'''
assert s.count(old) == 1
new = '''\t\tif (!reset && (dbg_alu < 600) &&
\t\t    mini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.execute.alu_unit.g_blocks[0].pe_execute_if[0].valid &&
\t\t    ((mini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.execute.alu_unit.g_blocks[0].pe_execute_if[0].data[464-:4] != 4'h1) ||
\t\t     (mini_physical_Vortex.g_clusters[0].cluster.g_sockets[0].socket.g_cores[0].core.execute.alu_unit.g_blocks[0].pe_result_if[0].data[180-:2] != 2'h0))) begin'''
s = s.replace(old, new, 1)
p.write_text(s)
print('ALU anomaly filter installed')
