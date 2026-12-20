import re
p='/mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-43082aff9f3673b6/6_final.v'
# find wire2 instance and its output net
text=open(p,errors='replace').read()
m=re.search(r'sky130_fd_sc_hd__\w+\s+wire2\s*\([^;]*?\);', text, re.S)
print(m.group(0) if m else 'not found')
if m:
    im=re.search(r'\.X\(([^)]+)\)', m.group(0))
    net=im.group(1)
    print('net',net)
    for mm in re.finditer(r'(\w+)\s*\([^;]*?\.A\('+re.escape(net)+r'\)[^;]*?\);', text, re.S):
        print('load', mm.group(0)[:200].replace('\n',' '))
    print('occurrences', len(re.findall(r'\b'+re.escape(net)+r'\b', text)))
