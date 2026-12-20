import re
src='/mnt/d/student-mini-v1-gpu-resign/work/runs/q0.guide'
dst='/mnt/d/student-mini-v1-gpu-resign/work/runs/net50126.m4.guide'
lines=open(src, errors='replace').read().splitlines()
start=None
for i,l in enumerate(lines):
    if l.strip()=='net50126':
        start=i; break
if start is None: raise SystemExit('not found')
out=['net50126','(']
i=start+2
while i<len(lines) and lines[i].strip()!=')':
    l=lines[i].strip()
    if l:
        # force the two long met3 runs onto met4
        if l in ('862500 2104500 1504200 2111400 met3',
                 '1497300 2097600 1814700 2104500 met3'):
            l=l.rsplit(' ',1)[0]+' met4'
        out.append(l)
    i+=1
out.append(')')
open(dst,'w').write('\n'.join(out)+'\n')
print('wrote',len(out)-3,'boxes')
