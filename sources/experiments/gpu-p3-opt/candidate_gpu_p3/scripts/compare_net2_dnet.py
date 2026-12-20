import re
R='/mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-43082aff9f3673b6'
for fn in ['6_final.spef','6_final.clock.spef']:
    text=open(R+'/'+fn, errors='replace').read()
    m=re.search(r'^\*D_NET \*9044 (\S+)(.*?)(?=^\*D_NET )', text, re.M|re.S)
    print('==',fn)
    if m:
        print('cap',m.group(1))
        print(m.group(2)[:1200])
    else:
        print('not found')
