import re
R='/mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-43082aff9f3673b6'
for fn in ['6_final.spef','6_final.clock.spef']:
    print('==',fn)
    text=open(R+'/'+fn, errors='replace').read()
    m=re.search(r'^\*[\d]+ net2\n(.*?)(?=^\*[\d]+ \S+\n)', text, re.M|re.S)
    if m:
        print(m.group(0)[:700])
    else:
        print('net2 not found')
