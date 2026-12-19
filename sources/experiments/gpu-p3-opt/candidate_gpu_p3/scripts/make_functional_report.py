import json
from pathlib import Path
src = Path('/mnt/d/student-mini-v1-cpu-gpu/data/records/gpu.jsonl')
records = [json.loads(line) for line in src.read_text().splitlines() if line.strip()]
out = Path('/mnt/d/student-mini-v1-gpu-resign/work/rebuild/gpu-functional-report.json')
out.write_text(json.dumps({'platform': 'gpu', 'records': records}, indent=1) + '\n')
print(len(records), out.stat().st_size)
