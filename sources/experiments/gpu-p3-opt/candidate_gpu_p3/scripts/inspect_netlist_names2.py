import re
R='/mnt/d/student-mini-v1-gpu-resign'
v=R+'/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-shift-q0/6_final.v'
text=open(v, errors='replace').read()
print('wire10259', 'wire10259' in text)
print('wire102', text.count('wire102'))
print('vortex_physical_top_q0_inst', text.count('vortex_physical_top_q0_inst'))
names=re.findall(r'^\s*([\\\w$\[\]./-]+)\s+\\?(\w+)\s*\(', text[:500000], re.M)
print('first instance names', names[:10])
# instances of type sky130
inst=re.findall(r'(sky130_fd_sc_hd__\w+)\s+(\S+)\s*\(', text)
print('num std cells', len(inst), inst[:5])
