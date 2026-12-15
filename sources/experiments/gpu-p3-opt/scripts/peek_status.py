import json
from pathlib import Path
for line in Path('/mnt/d/student-mini-v1-cpu-gpu/data/records/gpu.jsonl').read_text().splitlines():
    if not line.strip():
        continue
    r = json.loads(line)
    o = r['observation']
    if o['ordinal'] in (110, 120, 900, 950, 990):
        print(o['ordinal'], o['actual_status'], o['actual_bits'][:3])
