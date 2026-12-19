import re
R='/mnt/d/student-mini-v1-gpu-resign'
paths={
 'a27-orig': R+'/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-final-a27b5603e810eaa5/6_final.v',
 'shift': R+'/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-shift-q0/6_final.v',
 'q1': R+'/work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-3b5e548feab6024f/6_final.v',
}
for k,v in paths.items():
    try:
        text=open(v, errors='replace').read()
        print(k, 'wire10259' in text, 'wire102' in text, 'num cells', len(re.findall(r'sky130_fd_sc_hd__\w+', text)))
    except FileNotFoundError:
        print(k,'missing')
