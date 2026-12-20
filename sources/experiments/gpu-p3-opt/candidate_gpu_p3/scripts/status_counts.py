import json
from collections import Counter
from pathlib import Path
c = Counter()
for line in Path('/mnt/d/student-mini-v1-cpu-gpu/data/records/gpu.jsonl').read_text().splitlines():
    if line.strip():
        c[json.loads(line)['observation']['actual_status']] += 1
print(c)
