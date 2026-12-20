#!/usr/bin/env python3
"""Verify packaged CPU v2final top/bank netlist/SPEF/DEF/SDC SHA-256 against candidate result JSONs."""
import gzip, hashlib, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
CAND = ROOT / 'sources/experiments/p3-opt/candidate_nano_sw'
top = json.loads((CAND / 'physical/top_physical_results.json').read_text(encoding='utf-8'))
banks = json.loads((CAND / 'physical/bank_physical_results.json').read_text(encoding='utf-8'))
problems = []
def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()
def raw_sha(path):
    if str(path).endswith('.gz'):
        h = hashlib.sha256()
        with gzip.open(path, 'rb') as f:
            for c in iter(lambda: f.read(1 << 20), b''):
                h.update(c)
        return h.hexdigest()
    return sha(path)
entries = []
def record(rel, expected, kind):
    p = HERE / rel
    if not p.is_file():
        problems.append('missing ' + rel); return
    got = raw_sha(p)
    entries.append({'path': str(p.relative_to(ROOT)).replace('\\', '/'), 'kind': kind,
                    'sha256': sha(p), 'source_sha256': got, 'expected_sha256': expected,
                    'match': got == expected})
    if got != expected:
        problems.append(f'{rel}: {got} != {expected}')
tmap = {'6_final.v.gz': top['netlist_sha256'], '6_final.spef.gz': top['spef_sha256'],
        '6_final.def.gz': top['def_sha256'], '6_final.sdc': top['sdc_sha256']}
for rel, exp in tmap.items():
    record('top/' + rel, exp, 'top')
for b in banks['banks']:
    mod = b['module']
    bmap = {'6_final.v.gz': b['v_sha256'], '6_final.spef.gz': b['spef_sha256'],
            '6_final.sdc': b['sdc_sha256']}
    for rel, exp in bmap.items():
        record(f'banks/{mod}/{rel}', exp, 'bank')
out = {'kind': 'cpu-v2final-packaged-physical-artifacts',
       'note': 'gzip members decompress to the source SHA-256 recorded in top_physical_results.json / bank_physical_results.json; DEF bank hashes are recorded as packaged (not present in source JSON).',
       'problem_count': len(problems), 'problems': problems, 'files': entries}
(HERE / 'SHA256SUMS.json').write_text(json.dumps(out, indent=2), encoding='utf-8')
print(json.dumps({'problem_count': len(problems), 'problems': problems, 'checked': len(entries)}, indent=2))
raise SystemExit(1 if problems else 0)
