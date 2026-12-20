import json
from pathlib import Path
for p in [
    '/mnt/d/student-mini-v1-gpu-resign/work/runs/q0-shift/completion.json',
    '/mnt/d/student-mini-v1-gpu-resign/work/runs/3b5e548feab6024fa3bcf2408c1225b8cd008164a2534336b0fa4072c7f68bb5/completion.json',
]:
    d = json.loads(Path(p).read_text())
    print(p)
    print('status', d.get('status'))
    print('route_metrics', json.dumps(d.get('route_metrics'), indent=1)[:1200])
