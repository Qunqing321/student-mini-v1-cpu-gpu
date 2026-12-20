import re
src='/mnt/d/student-mini-v1-gpu-resign/work/runs/q0.guide'
dst='/mnt/d/student-mini-v1-gpu-resign/work/runs/net50126.m4.guide'
lines=open(src, errors='replace').read().splitlines()
start=None
for i,l in enumerate(lines):
    if l.strip()=='net50126':
        start=i; break
if start is None: raise SystemExit('net50126 not found')
out=['net50126','(']
i=start+2
while i < len(lines) and lines[i].strip()!=')':
    l=lines[i].strip()
    if l:
        parts=l.split()
        if parts[-1] in ('li1','met1','met2','met3','met4'):
            parts[-1]='met4'
        out.append(' '.join(parts))
    i+=1
out.append(')')
open(dst,'w').write('\n'.join(out)+'\n')
print('segments', len(out)-3)
print('\n'.join(out[:8]))
