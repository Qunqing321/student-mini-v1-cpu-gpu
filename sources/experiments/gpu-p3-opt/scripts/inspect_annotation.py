import json, sys
p = '/mnt/d/student-mini-v1-gpu-resign/work/power-test/q0/vortex_physical_top_q0/annotation.rpt'
text = open(p, errors='replace').read()
print(text[:1200])
print('...TAIL...')
print(text[-600:])
d = json.load(open('/mnt/d/student-mini-v1-gpu-resign/work/power-test/q0/vortex_physical_top_q0/power.json'))
print('keys', list(d))
print(json.dumps(d, indent=1)[:800])
