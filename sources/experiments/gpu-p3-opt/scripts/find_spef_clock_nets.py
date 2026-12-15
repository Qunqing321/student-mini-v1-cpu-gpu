import re
p='/mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-43082aff9f3673b6/6_final.spef'
text=open(p, errors='replace').read()
# name map: *id name
names={}
for m in re.finditer(r'^\*(\d+)\s+(\S+)\s*$', text, re.M):
    names[m.group(1)]=m.group(2)
hits=[(i,n) for i,n in names.items() if 'clk' in n.lower() or n=='net2' or n=='net1']
print('clock-like names:', hits[:20])
# check D_NET for these ids
for i,n in hits[:20]:
    if re.search(r'^\*D_NET \*'+i+r'\b', text, re.M):
        print('D_NET', i, n)
    else:
        print('no D_NET', i, n)
