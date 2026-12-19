import json
from pathlib import Path
rows = [json.loads(l) for l in Path('/mnt/d/student-mini-v1-cpu-gpu/data/records/gpu.jsonl').read_text().splitlines() if l.strip()]
for op in ('p1','p2','p3'):
    r = next(r for r in rows if r['case']['operator']==op and r['seed']==1)
    print(op, r['observation']['ordinal'], r['case']['id'])
