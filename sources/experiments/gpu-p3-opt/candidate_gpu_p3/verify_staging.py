#!/usr/bin/env python3
"""Verify staged GPU candidate evidence manifest and explicit HOLD gates."""
import hashlib, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
manifest = json.loads((ROOT/'evidence_manifest.json').read_text())
results = json.loads((ROOT/'results.json').read_text())
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''): h.update(b)
    return h.hexdigest()
errs=[]
for rel, rec in manifest['files'].items():
    p=ROOT/rel
    if not p.exists(): errs.append('missing '+rel); continue
    if sha(p)!=rec['sha256']: errs.append('sha mismatch '+rel)
    if p.stat().st_size!=rec['bytes']: errs.append('size mismatch '+rel)
g=results.get('gates',{})
for k in ('candidate_rtl_records_1000','candidate_nano_12_sessions_rtl','candidate_gate_level_samples_exact','candidate_block_power_30','candidate_official_latency2_resignoff'):
    if g.get(k) is not True: errs.append('expected measured gate true: '+k)
for k in ('candidate_full_postroute_replay_1000','candidate_gate_level_nano','candidate_top_level_power','promote'):
    if g.get(k) is not False: errs.append('expected HOLD gate false: '+k)
if results.get('status')!='HOLD': errs.append('staging status must stay HOLD')
print(json.dumps({'files_checked':len(manifest['files']),'errors':errs,'status':'PASS' if not errs else 'FAIL'},indent=2))
sys.exit(1 if errs else 0)
