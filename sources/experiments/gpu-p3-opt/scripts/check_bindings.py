#!/usr/bin/env python3
import hashlib
import json
from pathlib import Path
w = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-macro-boundary/a87e76dd6eec6854a09ac30a7943630dc2ec299629f5a27eeb333e1798a8448f')
j = json.loads((w / 'completion.json').read_text())
bad = []
for p, v in j.get('bindings', {}).items():
    h = hashlib.sha256(Path(p).read_bytes()).hexdigest()
    if h != v:
        bad.append((p, v, h))
print('bindings', len(j.get('bindings', {})), 'bad', len(bad))
for p, v, h in bad[:20]:
    print('BAD', p, v, h)
