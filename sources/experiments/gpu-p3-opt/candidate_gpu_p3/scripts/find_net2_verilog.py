import re
p='/mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-43082aff9f3673b6/6_final.ant.v'
text=open(p,errors='replace').read()
# print lines containing net2
for i,line in enumerate(text.splitlines(),1):
    if re.search(r'\bnet2\b', line):
        print(i, line.strip()[:200])
