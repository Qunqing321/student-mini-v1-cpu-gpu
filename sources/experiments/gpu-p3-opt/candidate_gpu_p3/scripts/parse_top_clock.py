import re
p='/mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-43082aff9f3673b6/6_final.v'
insts=[]
cur=None
for line in open(p, errors='replace'):
    s=line.strip()
    m=re.match(r'(sky130_fd_sc_hd__\w+)\s+(\S+)\s*\($', s)
    if m:
        cur={'cell':m.group(1),'inst':m.group(2),'A':None,'X':None}
        insts.append(cur); continue
    if cur:
        a=re.search(r'\.A\(([^)]*)\)', s)
        x=re.search(r'\.X\(([^)]*)\)', s)
        if a: cur['A']=a.group(1)
        if x: cur['X']=x.group(1)
        if s.startswith(');'):
            cur=None
clock=[i for i in insts if ('clk' in i['inst'] or i['inst'] in ('wire1','wire2'))]
for i in clock:
    print(i)
# loads of wire2 X
wire2=[i for i in insts if i['inst']=='wire2']
if wire2:
    net=wire2[0]['X']
    print('wire2 net',net)
    for i in insts:
        if i['A']==net: print('load',i)
