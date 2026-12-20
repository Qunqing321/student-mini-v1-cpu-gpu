import json
from pathlib import Path
R = Path('/mnt/d/student-mini-v1-gpu-resign')
paths = [
    R / 'work/runs/q0-shift/completion.json',
    R / 'work/runs/3b5e548feab6024fa3bcf2408c1225b8cd008164a2534336b0fa4072c7f68bb5/completion.json',
]
for p in paths:
    d = json.loads(p.read_text())
    print(p)
    print({k: d.get(k) for k in ('status', 'design', 'route_drc_errors', 'antenna_errors', 'timing', 'post_route_timing')})
    print('keys', sorted(d.keys()))
