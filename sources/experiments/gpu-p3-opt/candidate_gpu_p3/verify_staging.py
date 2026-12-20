#!/usr/bin/env python3
"""Verify staged GPU candidate evidence manifest, promotion gates, version binding and key numbers."""
import hashlib, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

def load(rel):
    return json.loads((ROOT / rel).read_text(encoding='utf-8'))

errs = []
manifest = load('evidence_manifest.json')
results = load('results.json')
for rel, rec in manifest['files'].items():
    p = ROOT / rel
    if not p.exists():
        errs.append('missing ' + rel)
        continue
    if sha(p) != rec['sha256']:
        errs.append('sha mismatch ' + rel)
    if p.stat().st_size != rec['bytes']:
        errs.append('size mismatch ' + rel)

# promotion gates all true
expected_true = [
    'candidate_rtl_records_1000',
    'candidate_nano_12_sessions_rtl',
    'candidate_gate_level_samples_exact',
    'candidate_full_postroute_replay_1000',
    'candidate_gate_level_nano',
    'candidate_block_power_30',
    'candidate_top_level_power',
    'candidate_official_latency2_resignoff',
    'candidate_open_question_gate_replay',
    'promote',
]
g = results.get('gates', {})
for k in expected_true:
    if g.get(k) is not True:
        errs.append('expected gate true: ' + k)
if results.get('status') != 'PROMOTE':
    errs.append('results status must be PROMOTE')
if results.get('holds'):
    errs.append('results holds must be empty after closure')

# release entry
try:
    rel = load('release-entry.json')
    if rel.get('status') != 'PROMOTE':
        errs.append('release-entry status must be PROMOTE')
    for k in expected_true:
        if rel.get('gates', {}).get(k) is not True:
            errs.append('release-entry gate not true: ' + k)
except Exception as e:
    errs.append('release-entry invalid: %s' % e)

# version binding present and bound to actual source/model/test files
try:
    vb = load('version_binding.json')
    if vb.get('candidate_sources', {}).get('student_mini.cu', {}).get('sha256') != sha(ROOT / 'source/student_mini.cu'):
        errs.append('version_binding student_mini.cu hash mismatch')
    if vb.get('model', {}).get('parameters') != 11344:
        errs.append('version_binding model parameters != 11344')
    for key, relpath in [('full_gate_replay_verified', 'evidence/official_latency2_evidence/gate/replay_full_verified_summary.json'),
                         ('nano_gate_replay_verified', 'evidence/official_latency2_evidence/nano/nano_verified_summary.json'),
                         ('fullchip_power_summary', 'evidence/official_latency2_evidence/power/power_fullchip_summary.json')]:
        if vb.get('evidence_bindings', {}).get(key, {}).get('sha256') != sha(ROOT / relpath):
            errs.append('version_binding evidence hash mismatch: ' + key)
except Exception as e:
    errs.append('version_binding invalid: %s' % e)

# key evidence numbers
try:
    gate = load('evidence/official_latency2_evidence/gate/replay_full_verified_summary.json')
    if not (gate.get('all_exact') is True and gate.get('expected_traces') == 2000 and gate.get('exact_traces') == 2000):
        errs.append('full gate replay summary not 2000/2000 exact')
    if gate.get('total_mismatched_cycles') != 0 or gate.get('total_races') != 0:
        errs.append('full gate replay mismatch/race nonzero')
except Exception as e:
    errs.append('gate replay summary invalid: %s' % e)
try:
    nano = load('evidence/official_latency2_evidence/nano/nano_verified_summary.json')
    if not (nano.get('all_exact') is True and nano.get('exact_questions') == 12):
        errs.append('nano gate replay not 12/12 exact')
except Exception as e:
    errs.append('nano summary invalid: %s' % e)
try:
    pwr = load('evidence/official_latency2_evidence/power/power_fullchip_summary.json')
    cand = pwr.get('candidate_30', {})
    if not (pwr.get('all_exact') is True and abs(cand.get('fullchip_average_mw', 0) - 1005.4376863185774) < 1e-6):
        errs.append('fullchip power summary numbers mismatch')
except Exception as e:
    errs.append('power summary invalid: %s' % e)
try:
    oq = load('evidence/nano_open_questions/open_question_gate_summary.json')
    if oq.get('all_exact') is not True:
        errs.append('open question gate replay not all exact')
except Exception as e:
    errs.append('open question summary invalid: %s' % e)

# chronological disclosures and actual run logs
try:
    for rel, needles in [
        ('B2_PREDICTION_CHRONOLOGY.md', ['97,452.6', '98,238', 'no standalone timestamped pre-file', 'primary_metric_prospective_20261220.md']),
        ('D4_PRIMARY_METRIC.md', ['P3 full-session time', '6,671,159', '4,754,659', 'first-token', 'inter-token', 'no backdating']),
        ('evidence/b2_preregistration/primary_metric_prospective_20261220.md', ['不得倒填', '不是', '2026-12-15', 'P3 完整会话时间']),
        ('evidence/logs/cleanroom_check.log', ['[cleanroom] environment check PASS']),
        ('evidence/logs/reproduce_verify.log', ['"checks": 83', '"ok": true', 'GPU optimization evidence verification complete.']),
    ]:
        p = ROOT / rel
        if not p.is_file():
            errs.append('missing scheduled evidence file: ' + rel)
            continue
        txt = p.read_text(encoding='utf-8', errors='replace')
        for needle in needles:
            if needle not in txt:
                errs.append('%s missing %r' % (rel, needle))
except Exception as e:
    errs.append('chronology/log evidence check failed: %s' % e)

# report current numbers / no stale typo
try:
    report = (ROOT / 'report/GPU_REPORT.md').read_text(encoding='utf-8')
    for needle in ['+0.020', '+0.055', '2000/2000', '1005.437686', '11,344-parameter',
                   'version_binding.json', 'B2_PREDICTION_CHRONOLOGY.md',
                   'D4_PRIMARY_METRIC.md', 'evidence/logs/cleanroom_check.log',
                   'evidence/logs/reproduce_verify.log']:
        if needle not in report:
            errs.append('report missing current reference/number: ' + needle)
    import re
    if re.search(r'(?<!1)1,344-parameter', report):
        errs.append('report still has stale 1,344-parameter typo')
except Exception as e:
    errs.append('report read failed: %s' % e)


# raw evidence / run-log / one-click script presence checks
try:
    for rel, needles in [
        ('evidence/logs/official_reproduce_20261219.log', ['Official latency-2 GPU reproduction complete.', 'EXIT=0']),
        ('evidence/logs/production_full_replay.log', ['SUMMARY lat2 exact=2000/2000 all_exact=True']),
        ('evidence/raw/board_baseline/records/0000-c0.json', []),
        ('evidence/raw/board_candidate_p3fast/records/0000-c0.json', []),
        ('evidence/raw/ablation_summary/summary.json', []),
        ('scripts/verify_gpu_deliverables_staged.py', []),
        ('scripts/cleanroom_bootstrap.sh', []),
        ('scripts/reproduce_gpu_optimization.sh', []),
        ('one_click_reproduce_gpu.sh', []),
    ]:
        p = ROOT / rel
        if not p.is_file():
            errs.append('missing raw/script evidence: ' + rel)
            continue
        if needles:
            txt = p.read_text(encoding='utf-8', errors='replace')
            for needle in needles:
                if needle not in txt:
                    errs.append('%s missing %r' % (rel, needle))
except Exception as e:
    errs.append('raw/script check failed: %s' % e)

# late closure evidence checks: full 1000 ablation, measured variant power, logs
try:
    full = load('evidence/ablation_full_summary/summary.json')
    final_key = 'final_candidate_1000' if 'final_candidate_1000' in full else 'final_candidate_on_subset'
    for key in ['scale_only', 'q22_only', 'route_only', 'runtime_inline', final_key]:
        v = full.get(key, {})
        if not (v.get('n') == 1000 and v.get('exact_pass') == 1000 and not v.get('exact_fail')):
            errs.append('full ablation summary not 1000/1000 exact: ' + key)
    if abs(full['scale_only']['all_gain_pct'] - 13.164727198133841) > 1e-6:
        errs.append('full ablation scale_only gain mismatch')
    if abs(full[final_key]['all_gain_pct'] - 25.741001196156923) > 1e-6:
        errs.append('full ablation final candidate gain mismatch')
except Exception as e:
    errs.append('full ablation summary invalid: %s' % e)
try:
    vp = load('evidence/variant_power/subset_power_summary.json')
    if len(vp.get('rows', [])) != 8 or not all(r.get('output_matches_golden') and r.get('replay_mismatched_cycles') == 0 and r.get('replay_races') == 0 for r in vp['rows']):
        errs.append('variant power subset rows not exact/golden-matched')
    by = {(r['ordinal'], r['variant']): r for r in vp['rows']}
    if abs(by[(660, 'cand')]['energy_mj'] - 1.0291441954873064) > 1e-6 or abs(by[(710, 'route_only')]['energy_mj'] - 0.31602395718016096) > 1e-6:
        errs.append('variant power subset numeric mismatch')
except Exception as e:
    errs.append('variant power subset invalid: %s' % e)
try:
    for rel, needles in [
        ('evidence/logs/official_reproduce_20261219.log', ['Official latency-2 GPU reproduction complete.', 'EXIT=0']),
        ('evidence/logs/production_full_replay.log', ['SUMMARY lat2 exact=2000/2000 all_exact=True']),
        ('evidence/logs/production_nano_full.log', ['FINISH nano completed=12 skipped=0 failed=0']),
        ('evidence/logs/activity_lat2_traces_complete_summary.json', ['"all_complete": true']),
        ('evidence/logs/production_power30.log', ['cand_average_block_power_mw']),
        ('evidence/logs/production_power_paired3.log', ['total_energy_delta_percent']),
        ('evidence/raw/board_baseline/records/0000-c0.json', []),
        ('evidence/raw/board_candidate_p3fast/records/0000-c0.json', []),
        ('evidence/raw/ablation_summary/summary.json', []),
        ('evidence/variant_power/replay_summary.json', ['gpu-variant-subset-reference-replay-summary-v1']),
        ('scripts/verify_gpu_deliverables_staged.py', []),
        ('one_click_reproduce_gpu.sh', []),
    ]:
        q = ROOT / rel
        if not q.is_file():
            errs.append('missing closure evidence: ' + rel)
            continue
        if needles:
            txt = q.read_text(encoding='utf-8', errors='replace')
            for nd in needles:
                if nd not in txt:
                    errs.append('%s missing %r' % (rel, nd))
except Exception as e:
    errs.append('closure evidence check failed: %s' % e)

# raw per-record evidence completeness and seed/input binding checks
try:
    raw = ROOT / 'evidence/raw'
    gate_dirs = sorted((raw / 'gate_full_replay').glob('base-0*')) + sorted((raw / 'gate_full_replay').glob('cand-0*'))
    if len(gate_dirs) != 2000:
        errs.append(f'gate_full_replay dir count {len(gate_dirs)} != 2000')
    for d in gate_dirs:
        for fn in ('replay_record.json', 'gatesim.json', 'gatesim.log'):
            if not (d / fn).is_file():
                errs.append('missing gate raw ' + str((d / fn).relative_to(ROOT)))
    nano_gate = sorted((raw / 'nano_gate_full').glob('q??'))
    if len(nano_gate) != 12:
        errs.append(f'nano_gate_full dir count {len(nano_gate)} != 12')
    for d in nano_gate:
        for fn in ('replay_record.json', 'gatesim.json', 'gatesim.log'):
            if not (d / fn).is_file():
                errs.append('missing nano gate raw ' + str((d / fn).relative_to(ROOT)))
    golden_path = ROOT.parents[3] / 'data/records/gpu.jsonl'
    goldens = [json.loads(line) for line in golden_path.read_text(encoding='utf-8').splitlines() if line.strip()]
    for bd in ('board_baseline', 'board_candidate_p3fast'):
        files = sorted((raw / bd / 'records').glob('*.json'))
        if len(files) != 1000:
            errs.append(f'{bd} raw record count {len(files)} != 1000')
        for p in files:
            r = json.loads(p.read_text(encoding='utf-8'))
            if 'seed' not in r or 'input_sha256' not in r:
                errs.append('missing seed/input_sha256 in ' + str(p.relative_to(ROOT)))
                break
            expected_status = goldens[r['ordinal']]['golden']['expected_status']
            if r.get('actual_status') != expected_status:
                errs.append(f"{bd} ordinal {r['ordinal']} actual_status {r.get('actual_status')} != golden {expected_status}")
                break
            if r.get('status_code') == 6 and r.get('actual_status') == 'BUS_ERROR' and r.get('device_fault') != 1:
                errs.append(f"{bd} ordinal {r['ordinal']} BUS_ERROR without device status fault=1")
                break
    for sub in ('nano_rtl_baseline', 'nano_rtl_candidate', 'nano_simx_baseline', 'nano_simx_candidate'):
        files = sorted((raw / sub / 'records').glob('*.json'))
        if len(files) != 12:
            errs.append(f'{sub} raw nano record count {len(files)} != 12')
        for p in files:
            r = json.loads(p.read_text(encoding='utf-8'))
            if 'seed' not in r or 'input_sha256' not in r or 'input_image_sha256' not in r:
                errs.append('missing seed/input image sha in ' + str(p.relative_to(ROOT)))
                break
    gate_sum = load('evidence/official_latency2_evidence/gate/replay_full_verified_summary.json')
    if len(gate_sum.get('rows', [])) != 2000 or not all('seed' in r and 'input_sha256' in r for r in gate_sum.get('rows', [])):
        errs.append('gate replay verified summary rows missing seed/input_sha256')
    if not (gate_sum.get('all_status_match_golden') is True
            and gate_sum.get('status_matches_golden_count') == 2000
            and all(r.get('status_matches_golden') is True for r in gate_sum.get('rows', []))):
        errs.append('gate replay canonical status not 2000/2000 golden match')
    ab = [json.loads(l) for l in (ROOT / 'evidence/ablation_full_summary/ablation.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    if len(ab) != 4000 or not all('seed' in r and 'input_sha256' in r for r in ab):
        errs.append('ablation_full_summary rows missing seed/input_sha256')
    nv = load('evidence/official_latency2_evidence/nano/nano_verified_summary.json')
    if len(nv.get('questions', [])) != 12 or not all('input_sha256' in q and 'input_image_sha256' in q for q in nv.get('questions', [])):
        errs.append('nano_verified_summary questions missing input_sha256')
except Exception as e:
    errs.append('raw seed/input evidence check failed: %s' % e)

print(json.dumps({'files_checked': len(manifest['files']), 'errors': errs, 'status': 'PASS' if not errs else 'FAIL'}, indent=2))
sys.exit(1 if errs else 0)
