from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()

old = 'assign src_valid[i] = (mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.g_cores[_gv_core_id_1].core.issue.g_slices[_gv_issue_id_1].issue_slice.operands.g_collectors[_gv_i_237].opc_scoreboard_if.data[28 + i] && (src_regs[i * 6+:6] != 0)) && ~opd_fetched_st1[i];'
assert s.count(old) == 1, s.count(old)
new = 'assign src_valid[i] = (src_regs[i * 6+:6] != 0) && ~opd_fetched_st1[i]; // gate replay: bypass suspect used_rs slice'
s = s.replace(old, new, 1)
p.write_text(s)
print('src_valid bypass installed')
