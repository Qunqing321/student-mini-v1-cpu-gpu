import re
R='/mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-shift-q0'
for fn in ['6_final.spef','6_final.clockroot.spef']:
    text=open(R+'/'+fn, errors='replace').read()
    # find name id for net50126
    m=re.search(r'^\*(\d+)\s+net50126\s*$', text, re.M)
    if not m:
        print(fn,'name not found'); continue
    i=m.group(1)
    d=re.search(r'^\*D_NET \*'+i+r' (\S+)', text, re.M)
    print(fn,'id',i,'cap',d.group(1) if d else 'no D_NET')
