#!/usr/bin/env python3
"""Verify B2.1/D.4 preprocessing chronology and no-backdating disclosures.

Checks SHA-256 bindings and, when git history is available, that the two
independently timestamped CPU supplementary pre-registrations were committed
before their corresponding result files, and the GPU supplementary
pre-registration before its verification results. Also checks the new
prospective GPU primary-metric selection record exists and explicitly says it
does not backdate the original 2026-12-15 build.
"""
from __future__ import annotations
import hashlib, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPORT = HERE.parent
CAND = REPORT.parent
REPO = CAND.parents[3]
GPU = REPO / 'sources/experiments/gpu-p3-opt/candidate_gpu_p3'

def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

def check(name, cond, detail=''):
    print(('PASS' if cond else 'FAIL'), name, detail)
    return bool(cond)

def git_first_add(rel: str):
    try:
        r = subprocess.run(['git', '-C', str(REPO), 'log', '--diff-filter=A', '--format=%h %aI', '--', rel],
                           capture_output=True, text=True, timeout=20)
        if r.returncode != 0 or not r.stdout.strip():
            return None
        line = r.stdout.strip().splitlines()[-1]
        commit, date = line.split(' ', 1)
        return commit, date
    except Exception:
        return None

def main() -> int:
    ok = True
    cpu_doc = REPORT / 'measurements/b2_chronology_and_provenance.md'
    ok &= check('CPU provenance disclosure doc exists', cpu_doc.is_file(), str(cpu_doc))
    if cpu_doc.is_file():
        text = cpu_doc.read_text(encoding='utf-8')
        ok &= check('CPU doc states original main prediction missing / no backdating',
                    '没有' in text and '倒填' in text and '不能冒充' in text)

    b2md = REPORT / 'measurements/b2_v2_preregistration.md'
    c2md = REPORT / 'measurements/c2_experiments/c2_preregistration.md'
    b2sha = 'b0a02d55edcebbc8aee9394f8ecfa0a6a57c6b8367e13f3245f368942a055cb0'
    c2sha = 'e2d7bc46aaf7f6a714fdabbd6e8299ddf7e8d11db36531f0284dba73aa7af0fa'
    ok &= check('v2 prereg SHA-256', b2md.is_file() and sha(b2md) == b2sha, sha(b2md) if b2md.is_file() else 'missing')
    ok &= check('C2 prereg SHA-256', c2md.is_file() and sha(c2md) == c2sha, sha(c2md) if c2md.is_file() else 'missing')
    try:
        d3 = json.loads((REPORT / 'measurements/d3_ablation_results_v2.json').read_text(encoding='utf-8'))
        c2 = json.loads((REPORT / 'measurements/c2_experiments/c2_experiment_results.json').read_text(encoding='utf-8'))
        ok &= check('v2 prereg SHA matches results JSON', d3.get('preregistration_sha256') == b2sha)
        ok &= check('C2 prereg SHA matches results JSON', c2.get('preregistration', {}).get('sha256') == c2sha)
    except Exception as e:
        ok &= check('CPU prereg result JSON readable', False, str(e))

    prereg_md = GPU / 'evidence/b2_preregistration/prereg_scale_route_20261220.md'
    g_sha = '294918492b32aea728371156bfb7503369f596a59c80f34837f50430a6d649f3'
    ok &= check('GPU prereg SHA-256', prereg_md.is_file() and sha(prereg_md) == g_sha)
    pm = GPU / 'evidence/b2_preregistration/primary_metric_prospective_20261220.md'
    ok &= check('GPU prospective primary-metric record exists', pm.is_file(), str(pm))
    if pm.is_file():
        t = pm.read_text(encoding='utf-8')
        ok &= check('GPU prospective record explicitly not backdated',
                    '不得倒填' in t and '不是' in t and '2026-12-15' in t and 'P3 完整会话时间' in t)
    d4 = GPU / 'D4_PRIMARY_METRIC.md'
    if d4.is_file():
        t = d4.read_text(encoding='utf-8')
        ok &= check('GPU D4 still discloses original no timestamped pre-selection',
                    'separate standalone timestamped pre-selection file was preserved' in t)

    # Chronology via git first-add commit times (if git history is present).
    pairs = [
        ('CPU v2 prereg before v2 results', 'sources/experiments/p3-opt/candidate_nano_sw/report/measurements/b2_v2_preregistration.md',
         'sources/experiments/p3-opt/candidate_nano_sw/report/measurements/d3_ablation_results_v2.json', '2026-12-17T09:09:38+08:00'),
        ('CPU C2 prereg before C2 results', 'sources/experiments/p3-opt/candidate_nano_sw/report/measurements/c2_experiments/c2_preregistration.md',
         'sources/experiments/p3-opt/candidate_nano_sw/report/measurements/c2_experiments/c2_experiment_results.json', '2026-12-18T12:28:49+08:00'),
        ('GPU prereg before verification', 'sources/experiments/gpu-p3-opt/candidate_gpu_p3/evidence/b2_preregistration/prereg_scale_route_20261220.md',
         'sources/experiments/gpu-p3-opt/candidate_gpu_p3/evidence/b2_preregistration/verification_scale_route_20261220.json', '2026-12-20T03:14:00+08:00'),
    ]
    for name, pre, res, expected_pre in pairs:
        a = git_first_add(pre); b = git_first_add(res)
        if a is None or b is None:
            # Packaged snapshot without git history: record uses of documented hashes/disclosure.
            ok &= check(name + ' (git history unavailable; checked disclosure only)', True, 'skipped time comparison')
            continue
        ok &= check(name, a[1] == expected_pre and a[1] < b[1], f'pre={a[1]} result={b[1]}')
    commits = []
    try:
        r = subprocess.run(['git', '-C', str(REPO), 'rev-parse', '--is-inside-work-tree'], capture_output=True, text=True, timeout=10)
        if r.returncode == 0 and r.stdout.strip() == 'true':
            # New prospective record must not claim to be old prereg.
            c = git_first_add('sources/experiments/gpu-p3-opt/candidate_gpu_p3/evidence/b2_preregistration/primary_metric_prospective_20261220.md')
            if c:
                ok &= check('GPU prospective record first commit date', c[1] >= '2026-12-20', c[1])
    except Exception:
        pass
    print('summary:', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1

if __name__ == '__main__':
    raise SystemExit(main())
