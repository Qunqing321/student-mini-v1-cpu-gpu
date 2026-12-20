import re, gzip
R='/mnt/d/student-mini-v1-gpu-resign'
v=R+'/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-shift-q0/6_final.v'
first=open(v, errors='replace').read(200000)
mods=re.findall(r'^module\s+(\S+)', first, re.M)
print('modules first 200k:', mods[:5])
text=gzip.open('/mnt/d/student-mini-v1-cpu-gpu/power/gpu/p1-seed01/window.saif.gz','rt',errors='replace').read()
for name in ['wire10259','vortex_physical_top_q0_inst','vortex_physical_top_q0']:
    print(name, 'in SAIF:', text.count('(INSTANCE '+name+'\n')+text.count('(INSTANCE '+name+' '))
# check if wire10259 exists as instance in netlist
print('wire10259 in 6_final.v:', 'wire10259' in open(v, errors='replace').read())
