import re
p='/mnt/d/student-mini-v1-gpu-resign/work/runs/q0-shift/worst-path.log'
text=open(p, errors='replace').read()
# first path block
start=text.index('Startpoint:')
end=text.index('data arrival time', start)
block=text[start:end]
nets=re.findall(r'^\s+(\S+) \(net\)', block, re.M)
print(len(nets))
print('\n'.join(nets))
