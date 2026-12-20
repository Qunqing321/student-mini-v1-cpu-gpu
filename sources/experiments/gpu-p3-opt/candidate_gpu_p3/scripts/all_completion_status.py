import json
from pathlib import Path
R = Path('/mnt/d/student-mini-v1-gpu-resign')
for p in sorted((R/'work/runs').glob('*/completion.json')):
    try:
        d = json.loads(p.read_text())
    except Exception:
        continue
    print(p.parent.name, d.get('status'), d.get('design'), d.get('route_metrics'))
print('--- q3 candidates')
for p in sorted((R/'work/orfs/results/sky130hd').glob('*/*/completion.json')):
    try:
        d=json.loads(p.read_text())
    except Exception:
        continue
    if 'q3' in str(p):
        print(p, d.get('status'), d.get('route_metrics'))
