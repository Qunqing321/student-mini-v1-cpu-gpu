import json, gzip
base='/mnt/d/student-mini-v1-cpu-gpu/power/gpu/p1-seed01'
for part in ['', '/q0', '/q1', '/q2', '/q3']:
    d=json.load(open(base+part+'/power.json'))
    print(part or '/top', {k: round(v['total']*1000,3) for k,v in d.items() if isinstance(v,dict) and 'total' in v})
print('--- baseline annotation top')
t=gzip.open(base+'/annotation.rpt.gz','rt',errors='replace').read()
print(t[:400])
print('--- q0 annotation')
t=gzip.open(base+'/q0/annotation.rpt.gz','rt',errors='replace').read()
print(t[:400])
