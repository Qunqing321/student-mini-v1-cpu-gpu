from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()
core = 'mini_physical_Vortex.g_clusters[_gv_cluster_id_1].cluster.g_sockets[_gv_socket_id_1].socket.g_cores[_gv_core_id_1].core'
old = f"2'd0: if ({core}.schedule_if.valid && !f_valid) begin"
assert s.count(old) == 1, s.count(old)
new = f"2'd0: if ({core}.schedule_if.valid && !f_valid && ({core}.schedule_if.data[29-:30] != 30'b0)) begin"
s = s.replace(old, new, 1)
p.write_text(s)
print('pre-CTA PC0 fetch suppressed')
