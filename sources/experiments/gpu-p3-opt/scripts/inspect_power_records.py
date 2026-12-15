import json
from pathlib import Path
R=Path('/mnt/d/student-mini-v1-gpu-resign')
p=R/'work/power-30/records-partial.json'
d=json.loads(p.read_text())
print('records', len(d))
keys=['top','q0_LL','q1_LR','q2_UL','q3_UR']
for w,rec in d.items():
    missing=[k for k in keys if k not in rec]
    if missing: print(w,'missing',missing)
print('first workload keys', list(next(iter(d.values())).keys()))
# baseline availability
base=Path('/mnt/d/student-mini-v1-cpu-gpu/power/gpu')
miss=[]
for w in sorted(d):
    for rel in ['power.json','q0/power.json','q1/power.json','q2/power.json','q3/power.json']:
        if not (base/w/rel).is_file(): miss.append(f'{w}/{rel}')
print('baseline missing', len(miss), miss[:10])
