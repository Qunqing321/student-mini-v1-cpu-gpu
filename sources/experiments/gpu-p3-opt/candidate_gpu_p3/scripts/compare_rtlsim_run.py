#!/usr/bin/env python3
import json
import re
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
log = Path('/mnt/c/Users/gg060/.local/share/opencode/shell/f24a3efdb3efc831824d73ebdf3dd38ea6c2a306/sh_25a80f7ee001qa1J1sVvr3eZK6.out').read_text(errors='replace')
pat = re.compile(r'^STUDENT_GPU ordinal=(\d+) status=(\d+) primitive=(-?\d+) bits=([0-9a-f,]*) selected=(.*)$', re.M)
STATUS = {0: 'OK', 1: 'BAD_DESCRIPTOR', 2: 'BAD_LENGTH', 4: 'NUMERIC_ERROR', 6: 'BUS_ERROR'}
run = {}
for m in pat.finditer(log):
    ordinal = int(m.group(1))
    bits = [int(x, 16) for x in m.group(4).split(',') if x]
    run[ordinal] = (STATUS.get(int(m.group(2)), m.group(2)), bits, m.group(5))
records = {}
rec_path = Path('/mnt/d/student-mini-v1-cpu-gpu/data/records/gpu.jsonl')
for line in rec_path.read_text().splitlines():
    if not line.strip():
        continue
    row = json.loads(line)
    obs = row['observation']
    records[obs['ordinal']] = (obs['actual_status'], list(obs['actual_bits']), obs.get('primitive'))
print('run cases', len(run), 'records', len(records))
bad = []
for ordinal, (status, bits, sel) in run.items():
    base = records.get(ordinal)
    if base is None:
        bad.append((ordinal, 'missing'))
        continue
    if status != base[0] or bits != base[1]:
        bad.append((ordinal, 'diff', status, base[0], bits[:4], base[1][:4]))
print('mismatches', len(bad))
for row in bad[:10]:
    print(row)
